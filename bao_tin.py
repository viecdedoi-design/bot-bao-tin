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
from moviepy import AudioFileClip, ImageClip
from PIL import Image, ImageDraw, ImageFont

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("CHAT_ID", "").strip()

# Bật/tắt quét thêm tin toàn cầu (True = lấy cả tin VN + tin lạ/hot quốc tế)
LAY_TIN_TOAN_CAU = True

TRUY_VAN_VN = (
    "(bắt giữ OR tạm giữ OR khởi tố OR triệt phá OR đua xe OR quái xế "
    "OR tai nạn OR camera hành trình OR lừa đảo OR xôn xao OR kỳ lạ)"
)

TRUY_VAN_QUOC_TE = (
    "(bizarre OR strange OR viral OR arrested OR caught on camera OR "
    "unbelievable OR world record OR mystery)"
)

TU_KHOA_LOAI_BO = [
    "tự tử", "treo cổ", "nhảy cầu", "tự sát", "suicide", "cảnh nóng", "khiêu dâm", "lộ clip nhạy cảm"
]

FILE_LICH_SU = "da_gui.json"
GIONG_DOC = "vi-VN-NamMinhNeural"

MAU_MO_DAU = [
    "Chuyện này đang làm cộng đồng mạng rôm rả: ",
    "Vừa nổi lên một pha khiến nhiều người phải dừng lại xem: ",
    "Tưởng chỉ là chuyện nhỏ thôi ai ngờ diễn biến lại như thế này: ",
    "Nghe qua sự việc này xem có đáng bàn không: ",
    "Mới đây lại xuất hiện thêm một câu chuyện thu hút nhiều chú ý: ",
    "Bên trời Tây cũng vừa có chuyện khiến dân mạng bàn tán: ",
]

MAU_CHUYEN_Y = [
    "Chi tiết cụ thể hơn là ",
    "Theo thông tin ghi nhận thì ",
    "Diễn biến tiếp theo cho thấy ",
    "Điểm đáng chú ý của vụ này là ",
    "Câu chuyện thực tế xoay quanh việc ",
]

MAU_KET_BAI = [
    "Gặp cảnh này anh em thấy thế nào, để lại bình luận nhé!",
    "Đúng là đời không thiếu chuyện bất ngờ, anh em cho thêm góc nhìn đi nào!",
    "Theo bạn thì câu chuyện này kết thúc ra sao?",
    "Nghe xong thấy có gì đáng lưu ý không, anh em cùng trao đổi nhé!",
    "Mỗi người một góc nhìn, bạn chấm tình huống này mấy điểm?",
    "Còn ai chưa rõ chi tiết thì bình luận góc nhìn phía dưới nhé!",
]


def tao_url_google_news(tu_khoa, quoc_te=False):
    q = urllib.parse.quote(f"{tu_khoa} when:2d")
    if quoc_te:
        return f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"
    return f"https://news.google.com/rss/search?q={q}&hl=vi&gl=VN&ceid=VN:vi"


def dich_sang_tieng_viet(text):
    if not text:
        return ""
    try:
        url = (
            "https://translate.googleapis.com/translate_a/single"
            f"?client=gtx&sl=auto&tl=vi&dt=t&q={urllib.parse.quote(text)}"
        )
        res = requests.get(url, timeout=10)
        if res.status_code == 200:
            data = res.json()
            dich = "".join(part[0] for part in data[0] if part and part[0])
            if dich.strip():
                return dich.strip()
    except Exception as e:
        print("Lỗi dịch tiếng Việt:", e)
    return text


def lam_sach_van_ban(raw_html):
    text = re.sub(r"<[^>]+>", " ", raw_html or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+-\s+[^-]+$", "", text).strip()
    return text


def doi_cach_dien_dat(text):
    thay_the = [
        (r"\bbị bắt\b", "chính thức bị lực lượng chức năng sờ gáy"),
        (r"\btạm giữ\b", "bị đưa về làm việc và tạm giữ"),
        (r"\bkhởi tố\b", "đã bị cơ quan điều tra ra quyết định khởi tố"),
        (r"\btriệt phá\b", "bị đánh sập và xử lý"),
        (r"\blừa đảo\b", "dùng chiêu trò giăng bẫy chiếm đoạt"),
        (r"\bđua xe\b", "tụ tập chạy ẩu, nẹt pô gây náo loạn"),
        (r"\btai nạn\b", "xảy ra va chạm sự cố trên đường"),
        (r"\bgây xôn xao\b", "khiến cộng đồng mạng bàn tán rôm rả"),
    ]
    ket_qua = text
    for mau, thay in thay_the:
        ket_qua = re.sub(mau, thay, ket_qua, flags=re.IGNORECASE)
    return ket_qua


def viet_lai_loi_doc(tieu_de, tom_tat):
    y_chinh = doi_cach_dien_dat(tieu_de)
    phu_y = doi_cach_dien_dat(tom_tat)
    phu_y_gon = phu_y[:140].rsplit(" ", 1)[0] if len(phu_y) > 140 else phu_y

    mo_dau = random.choice(MAU_MO_DAU)
    ket_bai = random.choice(MAU_KET_BAI)

    loi = f"{mo_dau}{y_chinh}. "
    if phu_y_gon and phu_y_gon.lower() not in y_chinh.lower():
        loi += f"{random.choice(MAU_CHUYEN_Y)}{phu_y_gon}. "
    loi += ket_bai

    if len(loi) > 480:
        loi = loi[:480].rsplit(" ", 1)[0] + f". {ket_bai}"
    return loi


def lay_anh_tu_trang_dich(url_google_news):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    try:
        res = requests.get(url_google_news, headers=headers, timeout=12, allow_redirects=True)
        if res.status_code == 200:
            m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', res.text, re.I)
            if not m:
                m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', res.text, re.I)
            if m:
                return html.unescape(m.group(1))
    except Exception as e:
        print("Không lấy được ảnh og:image:", e)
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
    communicate = edge_tts.Communicate(van_ban, GIONG_DOC, rate="+10%")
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


def tao_anh_nen_video(url_anh, tieu_de, file_anh_ra):
    W, H = 1140, 2028
    canvas = Image.new("RGB", (W, H), (14, 18, 29))
    draw = ImageDraw.Draw(canvas)

    draw.rectangle([(70, 150), (1070, 240)], fill=(220, 38, 38))
    font_muc = tai_font(40, dam=True)
    draw.text((100, 174), "CHUYỆN NÓNG & LẠ • KỂ LẠI KHÁC GÓC", font=font_muc, fill=(255, 255, 255))

    font_td = tai_font(56, dam=True)
    cac_dong_td = textwrap.wrap(tieu_de, width=28)[:4]
    y_text = 280
    for dong in cac_dong_td:
        draw.text((75, y_text), dong, font=font_td, fill=(255, 232, 102))
        y_text += 74

    vung_anh_top = y_text + 35
    vung_anh_cao = 820
    anh_bai = None
    if url_anh:
        try:
            r = requests.get(url_anh, timeout=15)
            if r.status_code == 200:
                with open("temp_raw.jpg", "wb") as f:
                    f.write(r.content)
                anh_bai = Image.open("temp_raw.jpg").convert("RGB")
        except Exception as e:
            print("Lỗi tải ảnh:", e)

    if anh_bai:
        ti_le = min(1000 / anh_bai.width, vung_anh_cao / anh_bai.height)
        w_moi = int(anh_bai.width * ti_le)
        h_moi = int(anh_bai.height * ti_le)
        anh_resize = anh_bai.resize((w_moi, h_moi), Image.Resampling.LANCZOS)
        draw.rounded_rectangle(
            [(W - w_moi) // 2 - 8, vung_anh_top + (vung_anh_cao - h_moi) // 2 - 8,
             (W + w_moi) // 2 + 8, vung_anh_top + (vung_anh_cao - h_moi) // 2 + h_moi + 8],
            radius=20,
            fill=(38, 48, 74),
        )
        x_dan = (W - w_moi) // 2
        y_dan = vung_anh_top + (vung_anh_cao - h_moi) // 2
        canvas.paste(anh_resize, (x_dan, y_dan))
    else:
        draw.rounded_rectangle([(70, vung_anh_top), (1070, vung_anh_top + 680)], radius=24, fill=(28, 36, 56))
        draw.rectangle([(70, vung_anh_top + 310), (1070, vung_anh_top + 370)], fill=(220, 38, 38))
        font_phu = tai_font(42, dam=True)
        draw.text((170, vung_anh_top + 318), "ĐANG CẬP NHẬT DIỄN BIẾN SỰ VIỆC", font=font_phu, fill=(255, 255, 255))

    font_footer = tai_font(40, dam=True)
    draw.text((155, 1785), "Bình luận góc nhìn của bạn ở phía dưới nhé!", font=font_footer, fill=(255, 255, 255))

    canvas.save(file_anh_ra, quality=92)


def dung_video_mp4(url_anh, tieu_de, loi_doc, file_mp4):
    file_mp3 = "temp_voice.mp3"
    file_anh = "temp_frame.jpg"

    asyncio.run(tao_file_giong_doc(loi_doc, file_mp3))
    tao_anh_nen_video(url_anh, tieu_de, file_anh)

    audio = AudioFileClip(file_mp3)
    thoi_luong = audio.duration + 0.5
    clip = (
        ImageClip(file_anh)
        .with_duration(thoi_luong)
        .resized(lambda t: 1.0 + 0.05 * (t / max(thoi_luong, 1)))
        .cropped(width=1080, height=1920, x_center=570, y_center=1014)
        .with_audio(audio)
    )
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

    cac_nguon = [(TRUY_VAN_VN, False)]
    if LAY_TIN_TOAN_CAU:
        cac_nguon.append((TRUY_VAN_QUOC_TE, True))

    for tu_khoa, la_quoc_te in cac_nguon:
        if tong_gui >= 3:
            break

        rss_url = tao_url_google_news(tu_khoa, quoc_te=la_quoc_te)
        feed = feedparser.parse(rss_url)

        for entry in getattr(feed, "entries", [])[:20]:
            if tong_gui >= 3:
                break

            link = getattr(entry, "link", "").strip()
            tieu_de = lam_sach_van_ban(getattr(entry, "title", ""))
            tom_tat = lam_sach_van_ban(getattr(entry, "summary", ""))
            if not tieu_de:
                continue

            if la_quoc_te:
                tieu_de = dich_sang_tieng_viet(tieu_de)
                tom_tat = dich_sang_tieng_viet(tom_tat)

            if tieu_de in da_gui:
                continue

            noi_dung_kiem_tra = f"{tieu_de} {tom_tat}".lower()
            if any(bad in noi_dung_kiem_tra for bad in TU_KHOA_LOAI_BO):
                continue

            url_anh = lay_anh_tu_trang_dich(link)
            loi_doc = viet_lai_loi_doc(tieu_de, tom_tat)

            file_mp4 = f"tin_{tong_gui + 1}.mp4"
            try:
                dung_video_mp4(url_anh, tieu_de, loi_doc, file_mp4)
                nhan_vung = "🌍 Quốc tế" if la_quoc_te else "🇻🇳 Trong nước"
                caption = (
                    f"🎬 [{nhan_vung}] {tieu_de}\n\n"
                    f"🔗 Nguồn đối chiếu: {link}"
                )
                if gui_video_telegram(file_mp4, caption):
                    da_gui.add(tieu_de)
                    co_tin_moi = True
                    tong_gui += 1
                    print(f"Đã dựng & gửi video ({nhan_vung}): {tieu_de}")
            except Exception as e:
                print("Lỗi dựng video:", e)

    if co_tin_moi:
        luu_lich_su(da_gui)

    print(f"Hoàn tất. Tổng video mới đã gửi: {tong_gui}")


if __name__ == "__main__":
    chay_quet_tin()
