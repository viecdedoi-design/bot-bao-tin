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
from moviepy import AudioFileClip, CompositeVideoClip, ImageClip, VideoFileClip, vfx
from PIL import Image, ImageDraw, ImageFont

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("CHAT_ID", "").strip()
PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY", "").strip()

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
    "Không ít người đang bàn tán xôn xao về vụ việc: ",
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


def chon_tu_khoa_video_pexels(tieu_de):
    td = tieu_de.lower()
    if any(k in td for k in ["xe", "giao thông", "đua", "tông", "va chạm", "cảnh sát", "bắt"]):
        return random.choice(["night city traffic", "police lights night", "highway cars night"])
    if any(k in td for k in ["tiền", "lừa", "ngân hàng", "vàng", "tài chính"]):
        return random.choice(["money counting", "smartphone finance", "city business night"])
    if any(k in td for k in ["vũ trụ", "kỳ lạ", "bí ẩn", "khoa học", "ai"]):
        return random.choice(["space galaxy stars", "abstract technology", "earth from space"])
    return random.choice(["city street night", "urban lifestyle", "breaking news abstract"])


def tai_video_nen_pexels(tieu_de, file_video_nen):
    if not PEXELS_API_KEY:
        return False
    tu_khoa = chon_tu_khoa_video_pexels(tieu_de)
    url = (
        "https://api.pexels.com/videos/search"
        f"?query={urllib.parse.quote(tu_khoa)}&orientation=portrait&size=medium&per_page=8"
    )
    headers = {"Authorization": PEXELS_API_KEY}
    try:
        res = requests.get(url, headers=headers, timeout=15)
        if res.status_code != 200:
            return False
        videos = res.json().get("videos", [])
        if not videos:
            return False
        chon = random.choice(videos)
        video_files = chon.get("video_files", [])
        link_mp4 = ""
        for vf in video_files:
            if vf.get("quality") in ("hd", "sd") and vf.get("width", 0) <= 1080:
                link_mp4 = vf.get("link", "")
                if vf.get("height", 0) > vf.get("width", 0):
                    break
        if not link_mp4 and video_files:
            link_mp4 = video_files[0].get("link", "")
        if not link_mp4:
            return False
        r_vid = requests.get(link_mp4, timeout=30)
        if r_vid.status_code == 200:
            with open(file_video_nen, "wb") as f:
                f.write(r_vid.content)
            return True
    except Exception as e:
        print("Lỗi tải video Pexels:", e)
    return False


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


def tao_lop_chu_overlay(tieu_de, file_png_overlay):
    W, H = 1080, 1920
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Khung nền tối bán trong suốt phía trên để chữ nổi bật trên nền video chuyển động
    draw.rounded_rectangle([(45, 115), (1035, 620)], radius=28, fill=(10, 14, 24, 205))
    draw.rounded_rectangle([(70, 140), (1010, 220)], radius=14, fill=(220, 38, 38, 245))

    font_muc = tai_font(36, dam=True)
    draw.text((95, 160), "CHUYỆN NÓNG & LẠ • GÓC NHÌN RIÊNG", font=font_muc, fill=(255, 255, 255, 255))

    font_td = tai_font(52, dam=True)
    cac_dong_td = textwrap.wrap(tieu_de, width=29)[:4]
    y_text = 250
    for dong in cac_dong_td:
        draw.text((75, y_text), dong, font=font_td, fill=(255, 232, 102, 255))
        y_text += 72

    # Thanh chân trang bán trong suốt
    draw.rounded_rectangle([(60, 1660), (1020, 1765)], radius=22, fill=(10, 14, 24, 205))
    font_footer = tai_font(36, dam=True)
    draw.text((135, 1692), "Bình luận góc nhìn của bạn ở phía dưới nhé!", font=font_footer, fill=(255, 255, 255, 255))

    overlay.save(file_png_overlay)


def dung_video_mp4(tieu_de, loi_doc, file_mp4):
    file_mp3 = "temp_voice.mp3"
    file_overlay = "temp_overlay.png"
    file_video_nen = "temp_bg.mp4"

    asyncio.run(tao_file_giong_doc(loi_doc, file_mp3))
    tao_lop_chu_overlay(tieu_de, file_overlay)

    audio = AudioFileClip(file_mp3)
    thoi_luong = audio.duration + 0.5

    co_video_nen = tai_video_nen_pexels(tieu_de, file_video_nen)

    if co_video_nen:
        nen_raw = VideoFileClip(file_video_nen).without_audio()
        nen_loop = nen_raw.with_effects([vfx.Loop(duration=thoi_luong)])
        # Căn vừa khung dọc 1080x1920
        ti_le = max(1080 / nen_loop.w, 1920 / nen_loop.h)
        nen_fit = (
            nen_loop.resized(ti_le)
            .cropped(width=1080, height=1920, x_center=int(nen_loop.w * ti_le / 2), y_center=int(nen_loop.h * ti_le / 2))
        )
        lop_chu = ImageClip(file_overlay).with_duration(thoi_luong)
        final_clip = CompositeVideoClip([nen_fit, lop_chu]).with_audio(audio)
        final_clip.write_videofile(file_mp4, fps=24, codec="libx264", audio_codec="aac", logger=None)
        final_clip.close()
        nen_raw.close()
    else:
        # Dự phòng nếu chưa gắn PEXELS_API_KEY: nền tối + chữ nổi bật
        nen_mau = Image.new("RGB", (1080, 1920), (16, 22, 36))
        ov = Image.open(file_overlay).convert("RGBA")
        nen_mau.paste(ov, (0, 0), ov)
        nen_mau.save("temp_fallback.jpg", quality=92)
        clip = ImageClip("temp_fallback.jpg").with_duration(thoi_luong).with_audio(audio)
        clip.write_videofile(file_mp4, fps=24, codec="libx264", audio_codec="aac", logger=None)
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

            loi_doc = viet_lai_loi_doc(tieu_de, tom_tat)
            file_mp4 = f"tin_{tong_gui + 1}.mp4"
            try:
                dung_video_mp4(tieu_de, loi_doc, file_mp4)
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
