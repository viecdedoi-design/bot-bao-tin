import asyncio
import html
import json
import os
import random
import re
import textwrap
import urllib.parse
import edge_tts
import feedparser
import requests
from PIL import Image, ImageDraw, ImageFont

try:
    from moviepy import AudioFileClip, ImageClip
    MOVIEPY_V2 = True
except ImportError:
    from moviepy.editor import AudioFileClip, ImageClip
    MOVIEPY_V2 = False

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("CHAT_ID", "").strip()

SO_VIDEO_MOI_LAN = 2
FILE_LICH_SU = "da_gui.json"
GIONG_DOC_AI = "vi-VN-NamMinhNeural"
CAU_CHOT_CUOI = "Follow tôi để lấy tin chính thống và sớm nhất."

GIOI_HAN_GIAY_TOI_DA = 300.0  # 5 phút
KY_TU_MOI_GIAY_GOC = 14.5

TRUY_VAN_TIN = (
    "(bắt giữ OR tạm giữ OR khởi tố OR triệt phá OR đua xe OR quái xế "
    "OR tai nạn OR camera hành trình OR xôn xao OR kỳ lạ)"
)

TU_KHOA_LOAI_BO = [
    "tự tử", "treo cổ", "nhảy cầu", "tự sát", "cảnh nóng", "khiêu dâm", "lộ clip nhạy cảm"
]

CUM_RAC_BO_QUA = [
    "cookie", "bình luận", "chia sẻ bài viết", "quảng cáo", "đọc thêm:",
    "tin liên quan", "xem thêm:", "theo dõi chúng tôi", "tải app",
    "bản quyền thuộc", "ảnh:", "nguồn ảnh", "xem clip:", "video:"
]


def tao_url_rss(tu_khoa):
    q = urllib.parse.quote(f"{tu_khoa} when:2d")
    return f"https://news.google.com/rss/search?q={q}&hl=vi&gl=VN&ceid=VN:vi"


def lam_sach_van_ban(raw_html):
    text = re.sub(r"<script[^>]*>.*?</script>", " ", raw_html or "", flags=re.S | re.I)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<figcaption[^>]*>.*?</figcaption>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def rut_gon_tieu_de(tieu_de):
    return re.sub(r"\s+-\s+[^-]+$", "", tieu_de).strip()


def chuan_hoa_so_sanh(cau):
    s = cau.lower()
    s = re.sub(r"[^\w\sàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def la_cau_hop_le(cau):
    if len(cau) < 20:
        return False
    low = cau.lower()
    if any(rac in low for rac in CUM_RAC_BO_QUA):
        return False
    return True


def tach_cau(van_ban):
    # Tách theo dấu chấm, chấm than, chấm hỏi hoặc xuống dòng
    parts = re.split(r"(?<=[.!?…])\s+|\n+", van_ban or "")
    ket_qua = []
    for p in parts:
        c = re.sub(r"\s+", " ", p).strip(" -–—•·")
        if la_cau_hop_le(c):
            if not c.endswith((".", "!", "?")):
                c += "."
            ket_qua.append(c)
    return ket_qua


def loc_cau_khong_lap(danh_sach_cau, da_co_chuan_hoa=None):
    if da_co_chuan_hoa is None:
        da_co_chuan_hoa = set()

    cau_sach = []
    for cau in danh_sach_cau:
        key = chuan_hoa_so_sanh(cau)
        if not key or len(key) < 15:
            continue

        # Bỏ qua nếu câu trùng khớp hoặc nằm gọn trong câu đã đọc trước đó
        bi_lap = False
        for da_doc in da_co_chuan_hoa:
            if key == da_doc or key in da_doc or da_doc in key:
                bi_lap = True
                break

        if bi_lap:
            continue

        da_co_chuan_hoa.add(key)
        cau_sach.append(cau)

    return cau_sach


def lay_thong_tin_bai_bao(url_google_news):
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
    }
    link_goc = url_google_news
    anh_url = ""
    noi_dung_sach = ""
    tai_duoc_bai = False

    try:
        res = requests.get(url_google_news, headers=headers, timeout=20, allow_redirects=True)
        if res.url:
            link_goc = res.url.strip()
        if res.status_code == 200 and res.text:
            m_img = re.search(
                r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
                res.text,
                re.I,
            )
            if not m_img:
                m_img = re.search(
                    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
                    res.text,
                    re.I,
                )
            if m_img:
                anh_url = html.unescape(m_img.group(1)).strip()

            cac_p = re.findall(r"<p[^>]*>(.*?)</p>", res.text, flags=re.S | re.I)
            tat_ca_cau = []
            for p in cac_p:
                clean_p = lam_sach_van_ban(p)
                if not clean_p:
                    continue
                tat_ca_cau.extend(tach_cau(clean_p))

            cau_khong_lap = loc_cau_khong_lap(tat_ca_cau)
            if cau_khong_lap:
                noi_dung_sach = " ".join(cau_khong_lap).strip()
                tai_duoc_bai = True
    except Exception as e:
        print("Lỗi tải trang báo:", e)

    print(
        f"Link đích: {link_goc} | tai_duoc={tai_duoc_bai} | "
        f"ky_tu={len(noi_dung_sach)} | co_anh={bool(anh_url)}"
    )
    return link_goc, anh_url, noi_dung_sach, tai_duoc_bai


def tao_loi_doc_ai(tieu_de, tom_tat_rss, noi_dung_sach, tai_duoc_bai):
    da_co = set()
    tieu_de_chuan = tieu_de.strip()
    if not tieu_de_chuan.endswith((".", "!", "?")):
        tieu_de_chuan += "."

    # Ghi nhận tiêu đề trước để thân bài không lặp lại nguyên tiêu đề
    loc_cau_khong_lap([tieu_de_chuan], da_co)

    nguon_than = noi_dung_sach if (tai_duoc_bai and noi_dung_sach) else (tom_tat_rss or "")
    cac_cau_than = loc_cau_khong_lap(tach_cau(nguon_than), da_co)

    if cac_cau_than:
        than_bai = " ".join(cac_cau_than).strip()
        return f"{tieu_de_chuan} {than_bai} {CAU_CHOT_CUOI}".strip()

    return f"{tieu_de_chuan} {CAU_CHOT_CUOI}".strip()


def tinh_toc_do_doc(van_ban):
    giay_uoc_tinh = (len(van_ban) / KY_TU_MOI_GIAY_GOC) / 1.05
    if giay_uoc_tinh <= GIOI_HAN_GIAY_TOI_DA:
        return "+5%"
    he_so = min(giay_uoc_tinh / GIOI_HAN_GIAY_TOI_DA, 1.55)
    phan_tram_tang = int(round((he_so - 1.0) * 100))
    return f"+{phan_tram_tang}%"


async def tao_giong_doc_mp3(van_ban, file_mp3, toc_do):
    communicate = edge_tts.Communicate(van_ban, GIONG_DOC_AI, rate=toc_do)
    await communicate.save(file_mp3)


def tai_font(co_chu):
    ds_font = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for path in ds_font:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, co_chu)
            except Exception:
                continue
    return ImageFont.load_default()


def ve_khung_video(tieu_de, anh_url, file_anh_ra):
    W, H = 1140, 2028
    img = Image.new("RGB", (W, H), (14, 17, 26))
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([(75, 140), (430, 205)], radius=16, fill=(220, 38, 38))
    draw.text((100, 155), "TIN NÓNG HÔM NAY", font=tai_font(32), fill=(255, 255, 255))

    font_td = tai_font(52)
    cac_dong = textwrap.wrap(tieu_de, width=26)[:4]
    y_td = 240
    for dong in cac_dong:
        draw.text((75, y_td), dong, font=font_td, fill=(255, 255, 255))
        y_td += 70

    vung_top = max(y_td + 30, 560)
    vung_cao = 1140
    anh_bai = None
    if anh_url:
        try:
            r = requests.get(anh_url, timeout=15)
            if r.status_code == 200 and r.content:
                with open("temp_raw.jpg", "wb") as f:
                    f.write(r.content)
                anh_bai = Image.open("temp_raw.jpg").convert("RGB")
        except Exception as e:
            print("Lỗi tải ảnh bài báo:", e)

    draw.rounded_rectangle([(75, vung_top), (W - 75, vung_top + vung_cao)], radius=24, fill=(24, 29, 44))
    if anh_bai:
        ti_le = min((W - 190) / anh_bai.width, (vung_cao - 40) / anh_bai.height)
        mw = max(1, int(anh_bai.width * ti_le))
        mh = max(1, int(anh_bai.height * ti_le))
        anh_resize = anh_bai.resize((mw, mh), Image.Resampling.LANCZOS)
        px = (W - mw) // 2
        py = vung_top + (vung_cao - mh) // 2
        img.paste(anh_resize, (px, py))
    else:
        font_mh = tai_font(42)
        dong_mh = textwrap.wrap(tieu_de, width=24)[:3]
        ym = vung_top + vung_cao // 2 - 70
        for dm in dong_mh:
            bb = draw.textbbox((0, 0), dm, font=font_mh)
            dw = bb[2] - bb[0]
            draw.text(((W - dw) // 2 - bb[0], ym), dm, font=font_mh, fill=(255, 232, 102))
            ym += 58

    img.save(file_anh_ra, quality=95)


def dung_video_ai_doc(tieu_de, anh_url, loi_doc, file_mp4):
    file_mp3 = "temp_ai_voice.mp3"
    file_anh = "temp_frame.jpg"

    toc_do = tinh_toc_do_doc(loi_doc)
    print(f"Tốc độ đọc AI áp dụng: {toc_do} (độ dài chữ: {len(loi_doc)})")

    asyncio.run(tao_giong_doc_mp3(loi_doc, file_mp3, toc_do))
    ve_khung_video(tieu_de, anh_url, file_anh)

    audio = AudioFileClip(file_mp3)
    thoi_luong = audio.duration + 0.5

    if MOVIEPY_V2:
        clip = (
            ImageClip(file_anh)
            .with_duration(thoi_luong)
            .resized(lambda t: 1.0 + 0.04 * (t / max(thoi_luong, 1)))
            .cropped(width=1080, height=1920, x_center=570, y_center=1014)
            .with_audio(audio)
        )
        clip.write_videofile(file_mp4, fps=24, codec="libx264", audio_codec="aac", logger=None)
    else:
        clip = (
            ImageClip(file_anh)
            .set_duration(thoi_luong)
            .resize(lambda t: 1.0 + 0.04 * (t / max(thoi_luong, 1)))
            .crop(width=1080, height=1920, x_center=570, y_center=1014)
            .set_audio(audio)
        )
        clip.write_videofile(file_mp4, fps=24, codec="libx264", audio_codec="aac", verbose=False, logger=None)

    clip.close()
    audio.close()


def gui_video_telegram(file_mp4, caption):
    if not BOT_TOKEN or not CHAT_ID:
        print("Thiếu BOT_TOKEN hoặc CHAT_ID trong biến môi trường.")
        return False
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendVideo"
    try:
        with open(file_mp4, "rb") as vid:
            files = {"video": vid}
            data = {
                "chat_id": CHAT_ID,
                "caption": caption[:1000],
                "supports_streaming": True,
            }
            res = requests.post(url, data=data, files=files, timeout=180)
            if res.status_code != 200:
                print("Telegram trả về lỗi:", res.status_code, res.text[:300])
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


def chay_tao_video_tin():
    da_gui = tai_lich_su()
    feed = feedparser.parse(tao_url_rss(TRUY_VAN_TIN))
    entries = list(getattr(feed, "entries", []))
    random.shuffle(entries)

    tong_gui = 0
    co_moi = False

    for entry in entries:
        if tong_gui >= SO_VIDEO_MOI_LAN:
            break
        link_rss = getattr(entry, "link", "").strip()
        tieu_de_goc = lam_sach_van_ban(getattr(entry, "title", ""))
        tieu_de = rut_gon_tieu_de(tieu_de_goc)
        tom_tat_rss = lam_sach_van_ban(getattr(entry, "summary", ""))

        if not tieu_de or tieu_de in da_gui:
            continue
        if any(bad in f"{tieu_de} {tom_tat_rss}".lower() for bad in TU_KHOA_LOAI_BO):
            continue

        link_goc, anh_url, noi_dung_sach, tai_duoc_bai = lay_thong_tin_bai_bao(link_rss)
        loi_doc = tao_loi_doc_ai(tieu_de, tom_tat_rss, noi_dung_sach, tai_duoc_bai)
        file_mp4 = f"video_tin_{tong_gui + 1}.mp4"

        try:
            dung_video_ai_doc(tieu_de, anh_url, loi_doc, file_mp4)
            che_do = "toàn văn" if tai_duoc_bai else "tóm tắt RSS"
            caption = f"🎬 [{che_do}] {tieu_de}\n🔗 {link_goc}"
            if gui_video_telegram(file_mp4, caption):
                da_gui.add(tieu_de)
                tong_gui += 1
                co_moi = True
                print("Đã gửi video:", tieu_de)
        except Exception as e:
            print("Lỗi dựng/gửi video:", e)

    if co_moi:
        luu_lich_su(da_gui)

    print(f"Hoàn tất. Đã gửi {tong_gui} video.")


if __name__ == "__main__":
    chay_tao_video_tin()
