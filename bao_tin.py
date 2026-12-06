import html
import json
import os
import re
import feedparser
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("CHAT_ID", "").strip()

NGUON_RSS = {
    "Thời sự & Chính sách": "https://vnexpress.net/rss/thoi-su.rss",
    "Giao thông & Xe cộ": "https://vnexpress.net/rss/oto-xe-may.rss",
    "Pháp luật & Cảnh báo": "https://vnexpress.net/rss/phap-luat.rss",
    "Đời sống & Sức khỏe": "https://vnexpress.net/rss/doi-song.rss",
    "Công nghệ & Mẹo hay": "https://vnexpress.net/rss/khoa-hoc-cong-nghe.rss",
    "Kinh tế & Tiêu dùng": "https://vnexpress.net/rss/kinh-doanh.rss",
}

TU_KHOA_CHON_LOC = [
    "giao thông", "tài xế", "cao tốc", "phạt nguội", "cảnh báo", "cấm đường",
    "phân luồng", "biển báo", "ô tô", "xe máy", "đăng kiểm", "tai nạn",
    "quy định", "nghị định", "luật", "lương", "thưởng", "giá xăng", "giá vàng",
    "giá điện", "lãi suất", "lừa đảo", "thực phẩm bẩn", "ngộ độc", "sức khỏe",
    "thời tiết", "bão", "mưa lớn", "sạt lở", "ai", "ứng dụng", "mạng xã hội",
    "điện thoại", "mẹo", "bí quyết", "khám phá"
]

TU_KHOA_LOAI_BO = [
    "hoa hậu", "ngọc trinh", "showbiz", "sao việt", "mv mới", "phim chiếu rạp",
    "tình cảm", "ngoại tình", "vợ chồng", "giải trí"
]

FILE_LICH_SU = "da_gui.json"


def lam_sach_van_ban(raw_html):
    text = re.sub(r"<[^>]+>", " ", raw_html or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tai_lich_su():
    if os.path.exists(FILE_LICH_SU):
        try:
            with open(FILE_LICH_SU, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception:
            return set()
    return set()


def luu_lich_su(da_gui):
    with open(FILE_LICH_SU, "w", encoding="utf-8") as f:
        json.dump(sorted(list(da_gui)), f, ensure_ascii=False, indent=2)


def gui_telegram(noi_dung):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": noi_dung,
        "disable_web_page_preview": True,
    }
    try:
        res = requests.post(url, json=payload, timeout=15)
        return res.status_code == 200
    except Exception as e:
        print("Lỗi gửi Telegram:", e)
        return False


def chay_quet_tin():
    da_gui = tai_lich_su()
    co_tin_moi = False
    tong_gui = 0

    for chuyen_muc, rss_url in NGUON_RSS.items():
        feed = feedparser.parse(rss_url)
        da_gui_muc = 0

        for entry in getattr(feed, "entries", [])[:15]:
            link = getattr(entry, "link", "").strip()
            if not link or link in da_gui:
                continue

            tieu_de = lam_sach_van_ban(getattr(entry, "title", ""))
            tom_tat = lam_sach_van_ban(getattr(entry, "summary", ""))
            noi_dung_kiem_tra = f"{tieu_de} {tom_tat}".lower()

            if any(bad in noi_dung_kiem_tra for bad in TU_KHOA_LOAI_BO):
                continue

            if not any(kw in noi_dung_kiem_tra for kw in TU_KHOA_CHON_LOC):
                continue

            loi_doc = f"{tieu_de}. {tom_tat}".strip()
            if len(loi_doc) > 420:
                loi_doc = loi_doc[:420].rsplit(" ", 1)[0] + "..."

            tin_nhan = (
                f"[{chuyen_muc}]\n"
                f"Tiêu đề: {tieu_de}\n\n"
                f"Lời đọc TTS:\n"
                f"{loi_doc} Follow kênh để nhận tin nhanh và sớm nhất.\n\n"
                f"Link gốc: {link}"
            )

            if gui_telegram(tin_nhan):
                da_gui.add(link)
                co_tin_moi = True
                da_gui_muc += 1
                tong_gui += 1
                print(f"Đã gửi [{chuyen_muc}]: {tieu_de}")

            if da_gui_muc >= 2:
                break

    if co_tin_moi:
        luu_lich_su(da_gui)

    print(f"Hoàn tất. Tổng tin mới đã gửi: {tong_gui}")


if __name__ == "__main__":
    chay_quet_tin()
