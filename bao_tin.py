import html
import json
import os
import random
import re
import urllib.parse
import feedparser
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("CHAT_ID", "").strip()
PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY", "").strip()

SO_MUC_MOI_LAN = 6
FILE_LICH_SU = "da_gui.json"

TRUY_VAN_TIN = (
    "(bắt giữ OR tạm giữ OR khởi tố OR triệt phá OR đua xe OR quái xế "
    "OR tai nạn OR camera hành trình OR xôn xao OR kỳ lạ)"
)

TU_KHOA_LOAI_BO = [
    "tự tử", "treo cổ", "nhảy cầu", "tự sát", "cảnh nóng", "khiêu dâm", "lộ clip nhạy cảm"
]


def tao_url_rss(tu_khoa):
    q = urllib.parse.quote(f"{tu_khoa} when:2d")
    return f"https://news.google.com/rss/search?q={q}&hl=vi&gl=VN&ceid=VN:vi"


def lam_sach_van_ban(raw_html):
    text = re.sub(r"<[^>]+>", " ", raw_html or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+-\s+[^-]+$", "", text).strip()
    return text


def lay_anh_tu_trang_dich(url_google_news):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    try:
        res = requests.get(url_google_news, headers=headers, timeout=12, allow_redirects=True)
        if res.status_code == 200:
            m = re.search(
                r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
                res.text,
                re.I,
            )
            if not m:
                m = re.search(
                    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
                    res.text,
                    re.I,
                )
            if m:
                return html.unescape(m.group(1))
    except Exception as e:
        print("Không lấy được ảnh:", e)
    return ""


def tim_video_pexels(tu_khoa):
    if not PEXELS_API_KEY:
        return ""
    url = (
        "https://api.pexels.com/videos/search"
        f"?query={urllib.parse.quote(tu_khoa)}&orientation=portrait&size=medium&per_page=6"
    )
    headers = {"Authorization": PEXELS_API_KEY}
    try:
        res = requests.get(url, headers=headers, timeout=15)
        if res.status_code == 200:
            videos = res.json().get("videos", [])
            if videos:
                chon = random.choice(videos)
                for vf in chon.get("video_files", []):
                    link = vf.get("link", "")
                    if link and vf.get("width", 0) <= 1080:
                        return link
                if chon.get("video_files"):
                    return chon["video_files"][0].get("link", "")
    except Exception as e:
        print("Lỗi tìm video Pexels:", e)
    return ""


def gui_anh_telegram(url_anh, caption):
    try:
        r = requests.get(url_anh, timeout=15)
        if r.status_code != 200 or not r.content:
            return False
        with open("temp_img.jpg", "wb") as f:
            f.write(r.content)
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
        with open("temp_img.jpg", "rb") as photo:
            res = requests.post(
                url,
                data={"chat_id": CHAT_ID, "caption": caption[:1000]},
                files={"photo": photo},
                timeout=30,
            )
            return res.status_code == 200
    except Exception as e:
        print("Lỗi gửi ảnh Telegram:", e)
        return False


def gui_video_telegram(url_video, caption):
    try:
        r = requests.get(url_video, timeout=30)
        if r.status_code != 200 or not r.content:
            return False
        with open("temp_vid.mp4", "wb") as f:
            f.write(r.content)
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendVideo"
        with open("temp_vid.mp4", "rb") as vid:
            res = requests.post(
                url,
                data={"chat_id": CHAT_ID, "caption": caption[:1000], "supports_streaming": True},
                files={"video": vid},
                timeout=60,
            )
            return res.status_code == 200
    except Exception as e:
        print("Lỗi gửi video Telegram:", e)
        return False


def tai_lich_su():
    if os.path.exists(FILE_LICH_SU):
        try:
            with open(FILE_LICH_SU, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return set(data)
        except Exception:
            pass
    return set()


def luu_lich_su(da_gui):
    with open(FILE_LICH_SU, "w", encoding="utf-8") as f:
        json.dump(sorted(list(da_gui)), f, ensure_ascii=False, indent=2)


def chay_lay_anh_video():
    da_gui = tai_lich_su()
    feed = feedparser.parse(tao_url_rss(TRUY_VAN_TIN))
    entries = list(getattr(feed, "entries", []))
    random.shuffle(entries)

    tong_gui = 0
    co_moi = False

    # 1. Lấy ảnh từ các tin mới có ảnh
    for entry in entries:
        if tong_gui >= SO_MUC_MOI_LAN:
            break
        link = getattr(entry, "link", "").strip()
        tieu_de = lam_sach_van_ban(getattr(entry, "title", ""))
        if not tieu_de or tieu_de in da_gui:
            continue
        if any(bad in tieu_de.lower() for bad in TU_KHOA_LOAI_BO):
            continue

        url_anh = lay_anh_tu_trang_dich(link)
        if not url_anh:
            continue

        caption = f"🖼️ {tieu_de}\n🔗 {link}"
        if gui_anh_telegram(url_anh, caption):
            da_gui.add(tieu_de)
            tong_gui += 1
            co_moi = True
            print("Đã gửi ảnh:", tieu_de)

    # 2. Nếu có PEXELS_API_KEY, gửi kèm 1 video tư liệu ngắn
    if PEXELS_API_KEY:
        url_vid = tim_video_pexels("city street night traffic")
        if url_vid and f"vid::{url_vid}" not in da_gui:
            if gui_video_telegram(url_vid, "🎥 Video tư liệu ngắn"):
                da_gui.add(f"vid::{url_vid}")
                tong_gui += 1
                co_moi = True
                print("Đã gửi video tư liệu.")

    if co_moi:
        luu_lich_su(da_gui)

    print(f"Hoàn tất. Tổng ảnh/video đã gửi: {tong_gui}")


if __name__ == "__main__":
    chay_lay_anh_video()
