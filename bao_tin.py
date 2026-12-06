import asyncio
import html
import json
import os
import re
import textwrap
import edge_tts
import feedparser
import requests
from moviepy import AudioFileClip, ImageClip
from PIL import Image, ImageDraw, ImageFont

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
GIONG_DOC = "vi-VN-NamMinhNeural"  # Đổi thành "vi-VN-HoaiMyNeural" nếu muốn giọng nữ


def lam_sach_van_ban(raw_html):
    text = re.sub(r"<[^>]+>", " ", raw_html or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def trich_xuat_anh(entry):
    summary = getattr(entry, "summary", "") or ""
    m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', summary)
    if m:
        return html.unescape(m.group(1))
    enclosures = getattr(entry, "enclosures", []) or []
    for enc in enclosures:
        href = enc.get("href", "")
        if href:
            return href
    return ""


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


async def tao_file_giong_doc(van_ban, file_mp3):
    communicate = edge_tts.Communicate(van_ban, GIONG_DOC, rate="+8%")
    await communicate.save(file_mp3)


def tai_font(co_chu, dam=True):
    ds_font = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if dam else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if dam else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in ds_font:
        if os.path.exists(path):
            return ImageFont.truetype(path, co_chu)
    return ImageFont.load_default()


def tao_anh_nen_video(url_anh, chuyen_muc, tieu_de, file_anh_ra):
    W, H = 1080, 1920
    canvas = Image.new("RGB", (W, H), (18, 22, 33))
    draw = ImageDraw.Draw(canvas)

    draw.rectangle([(60, 150), (1020, 235)], fill=(214, 40, 40))
    font_muc = tai_font(40, dam=True)
    draw.text((90, 170), f"TIN NHANH • {chuyen_muc.upper()}", font=font_muc, fill=(255, 255, 255))

    font_td = tai_font(54, dam=True)
    cac_dong_td = textwrap.wrap(tieu_de, width=30)[:4]
    y_text = 275
    for dong in cac_dong_td:
        draw.text((65, y_text), dong, font=font_td, fill=(255, 230, 102))
        y_text += 72

    vung_anh_top = y_text + 35
    vung_anh_cao = 760
    anh_bai = None
    if url_anh:
        try:
            r = requests.get(url_anh, timeout=15)
            if r.status_code == 200:
                with open("temp_raw.jpg", "wb") as f:
                    f.write(r.content)
                anh_bai = Image.open("temp_raw.jpg").convert("RGB")
        except Exception as e:
            print("Không tải được ảnh bài báo:", e)

    if anh_bai:
        ti_le = min(960 / anh_bai.width, vung_anh_cao / anh_bai.height)
        w_moi = int(anh_bai.width * ti_le)
        h_moi = int(anh_bai.height * ti_le)
        anh_resize = anh_bai.resize((w_moi, h_moi), Image.Resampling.LANCZOS)
        x_dan = (W - w_moi) // 2
        y_dan = vung_anh_top + (vung_anh_cao - h_moi) // 2
        canvas.paste(anh_resize, (x_dan, y_dan))
    else:
        draw.rectangle([(60, vung_anh_top), (1020, vung_anh_top + 600)], fill=(34, 42, 62))
        font_phu = tai_font(44, dam=False)
        draw.text((280, vung_anh_top + 270), "TỔNG HỢP TIN TỨC MỚI NHẤT", font=font_phu, fill=(200, 210, 230))

    font_footer = tai_font(38, dam=True)
    draw.text((135, 1690), "Follow kênh để cập nhật tin nhanh mỗi ngày!", font=font_footer, fill=(235, 240, 250))

    canvas.save(file_anh_ra, quality=92)


def dung_video_mp4(url_anh, chuyen_muc, tieu_de, loi_doc, file_mp4):
    file_mp3 = "temp_voice.mp3"
    file_anh = "temp_frame.jpg"

    asyncio.run(tao_file_giong_doc(loi_doc, file_mp3))
    tao_anh_nen_video(url_anh, chuyen_muc, tieu_de, file_anh)

    audio = AudioFileClip(file_mp3)
    clip = ImageClip(file_anh).with_duration(audio.duration + 0.5).with_audio(audio)
    clip.write_videofile(
        file_mp4,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        logger=None,
    )
    clip.close()
    audio.close()


def gui_video_telegram(file_mp4, caption):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendVideo"
    try:
        with open(file_mp4, "rb") as vid:
            files = {"video": vid}
            data = {
                "chat_id": CHAT_ID,
                "caption": caption[:1000],
                "supports_streaming": True,
            }
            res = requests.post(url, data=data, files=files, timeout=60)
            return res.status_code == 200
    except Exception as e:
        print("Lỗi gửi video Telegram:", e)
        return False


def chay_quet_tin():
    da_gui = tai_lich_su()
    co_tin_moi = False
    tong_gui = 0

    for chuyen_muc, rss_url in NGUON_RSS.items():
        if tong_gui >= 3:
            break

        feed = feedparser.parse(rss_url)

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

            url_anh = trich_xuat_anh(entry)
            loi_doc = f"{tieu_de}. {tom_tat} Follow kênh để nhận tin nhanh và sớm nhất."
            if len(loi_doc) > 460:
                loi_doc = loi_doc[:460].rsplit(" ", 1)[0] + ". Follow kênh để nhận tin nhanh và sớm nhất."

            file_mp4 = f"tin_{tong_gui + 1}.mp4"
            try:
                dung_video_mp4(url_anh, chuyen_muc, tieu_de, loi_doc, file_mp4)
                caption = (
                    f"🎬 [{chuyen_muc}]\n"
                    f"{tieu_de}\n\n"
                    f"🔗 Nguồn kiểm chứng: {link}"
                )
                if gui_video_telegram(file_mp4, caption):
                    da_gui.add(link)
                    co_tin_moi = True
                    tong_gui += 1
                    print(f"Đã dựng & gửi video [{chuyen_muc}]: {tieu_de}")
            except Exception as e:
                print("Lỗi dựng video:", e)

            if tong_gui >= 3:
                break

    if co_tin_moi:
        luu_lich_su(da_gui)

    print(f"Hoàn tất. Tổng video mới đã gửi: {tong_gui}")


if __name__ == "__main__":
    chay_quet_tin()
