import json
import os
import random
import textwrap
import requests
from moviepy import AudioClip, ImageClip
from PIL import Image, ImageDraw, ImageFont

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("CHAT_ID", "").strip()

FILE_LICH_SU = "da_gui.json"
THOI_LUONG_VIDEO = 11.0

# Kho nội dung các tuổi & câu thâm thúy ngắn gọn
DANH_SACH_BAI = [
    {
        "tuoi": "TUỔI CANH NGỌ",
        "bieu_tuong": "🐴",
        "mau_nen": (26, 20, 38),
        "mau_nhan": (255, 196, 54),
        "loi_tham_thuy": [
            "Bề ngoài phóng khoáng, hay cười cho qua,",
            "Nhưng trong lòng gánh đủ chuyện không nói ra.",
            "Càng va vấp càng cứng cáp, không chịu khuất phục trước sóng gió.",
            "Các bạn thấy thế nào?",
        ],
    },
    {
        "tuoi": "TUỔI ẤT HỢI",
        "bieu_tuong": "🐷",
        "mau_nen": (18, 32, 38),
        "mau_nhan": (74, 222, 128),
        "loi_tham_thuy": [
            "Hiền lành không có nghĩa là dễ bắt nạt,",
            "Chỉ là chọn im lặng để giữ bình yên cho mình.",
            "Ai chân thành sẽ giữ trọn, ai giả tạo tự khắc rời xa.",
            "Các bạn thấy thế nào?",
        ],
    },
    {
        "tuoi": "TUỔI ĐINH MÃO",
        "bieu_tuong": "🐇",
        "mau_nen": (36, 20, 28),
        "mau_nhan": (251, 113, 133),
        "loi_tham_thuy": [
            "Nhìn nhẹ nhàng vậy thôi nhưng tâm tư sâu lắm,",
            "Chuyện gì cũng để bụng, ít khi than thở nửa lời.",
            "Thời tới thì bước chân nào cũng vững vàng.",
            "Các bạn thấy thế nào?",
        ],
    },
    {
        "tuoi": "TUỔI BÍNH DẦN",
        "bieu_tuong": "🐯",
        "mau_nen": (34, 24, 16),
        "mau_nhan": (251, 146, 60),
        "loi_tham_thuy": [
            "Sống thẳng thắn, bộc trực, ghét vòng vo,",
            "Đôi khi mất lòng vì nói thật nhưng chưa từng hại ai.",
            "Càng về sau càng tự lập, tự mở đường cho chính mình.",
            "Các bạn thấy thế nào?",
        ],
    },
    {
        "tuoi": "TUỔI NHÂM TUẤT",
        "bieu_tuong": "🐕",
        "mau_nen": (20, 28, 46),
        "mau_nhan": (96, 165, 250),
        "loi_tham_thuy": [
            "Trọng nghĩa tình, sống có trước có sau,",
            "Nhưng càng hết lòng đôi khi càng dễ thiệt thòi.",
            "Học cách thương mình nhiều hơn thì mọi thứ mới nhẹ.",
            "Các bạn thấy thế nào?",
        ],
    },
    {
        "tuoi": "TUỔI QUÝ DẬU",
        "bieu_tuong": "🐓",
        "mau_nen": (32, 18, 42),
        "mau_nhan": (192, 132, 252),
        "loi_tham_thuy": [
            "Tỉnh táo, sắc sảo, nhìn người rất nhanh,",
            "Chẳng qua là lười tranh cãi những chuyện vô bổ.",
            "Im lặng quan sát rồi mới ra tay mới là cao tay.",
            "Các bạn thấy thế nào?",
        ],
    },
]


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


def tai_font(co_chu, dam=True):
    ds_font = [
        "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if dam else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if dam else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in ds_font:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, co_chu)
            except Exception:
                continue
    return ImageFont.load_default()


def ve_khung_hinh(bai, file_anh_ra):
    W, H = 1140, 2028
    nen_r, nen_g, nen_b = bai["mau_nen"]
    nhan_r, nhan_g, nhan_b = bai["mau_nhan"]

    img = Image.new("RGB", (W, H), (nen_r, nen_g, nen_b))
    draw = ImageDraw.Draw(img)

    # Vòng tròn trang trí phía sau biểu tượng
    tam_x, tam_y = W // 2, 540
    draw.ellipse(
        [(tam_x - 250, tam_y - 250), (tam_x + 250, tam_y + 250)],
        fill=(min(nen_r + 22, 255), min(nen_g + 22, 255), min(nen_b + 22, 255)),
        outline=(nhan_r, nhan_g, nhan_b),
        width=6,
    )

    # Vẽ biểu tượng tuổi (ưu tiên emoji nếu hệ thống có, kèm nhãn chữ dự phòng rõ nét)
    font_emoji = tai_font(210, dam=True)
    bieu_tuong = bai["bieu_tuong"]
    bbox_e = draw.textbbox((0, 0), bieu_tuong, font=font_emoji)
    ew, eh = bbox_e[2] - bbox_e[0], bbox_e[3] - bbox_e[1]
    draw.text((tam_x - ew // 2 - bbox_e[0], tam_y - eh // 2 - bbox_e[1]), bieu_tuong, font=font_emoji, fill=(255, 255, 255))

    # Nhãn tên tuổi nổi bật ở giữa
    tuoi = bai["tuoi"]
    font_tuoi = tai_font(64, dam=True)
    bbox_t = draw.textbbox((0, 0), tuoi, font=font_tuoi)
    tw, th = bbox_t[2] - bbox_t[0], bbox_t[3] - bbox_t[1]
    hop_x1 = tam_x - tw // 2 - 36
    hop_y1 = 840
    hop_x2 = tam_x + tw // 2 + 36
    hop_y2 = 840 + th + 34
    draw.rounded_rectangle([(hop_x1, hop_y1), (hop_x2, hop_y2)], radius=24, fill=(nhan_r, nhan_g, nhan_b))
    draw.text((tam_x - tw // 2 - bbox_t[0], hop_y1 + 15 - bbox_t[1]), tuoi, font=font_tuoi, fill=(15, 15, 20))

    # Khung chữ thâm thúy để người xem tự đọc dễ dàng
    draw.rounded_rectangle([(70, 995), (1070, 1790)], radius=32, fill=(10, 12, 20))

    font_cau = tai_font(44, dam=True)
    font_chot = tai_font(48, dam=True)
    y_hien_tai = 1050

    cac_dong = bai["loi_tham_thuy"]
    for idx, cau in enumerate(cac_dong):
        la_cau_chot = idx == len(cac_dong) - 1
        font_dung = font_chot if la_cau_chot else font_cau
        mau_chu = (nhan_r, nhan_g, nhan_b) if la_cau_chot else (248, 250, 252)
        if la_cau_chot:
            y_hien_tai += 26

        cac_dong_nho = textwrap.wrap(cau, width=30)
        for dong in cac_dong_nho:
            bb = draw.textbbox((0, 0), dong, font=font_dung)
            dw, dh = bb[2] - bb[0], bb[3] - bb[1]
            dx = (W - dw) // 2 - bb[0]
            draw.text((dx, y_hien_tai), dong, font=font_dung, fill=mau_chu)
            y_hien_tai += dh + 18

    img.save(file_anh_ra, quality=95)


def dung_video_tuoi(bai, file_mp4):
    file_anh = "temp_tuoi.jpg"
    ve_khung_hinh(bai, file_anh)

    # Âm thanh im lặng nhẹ để tương thích tốt khi đăng lên TikTok/Reels
    audio_im = AudioClip(lambda t: 0.0, duration=THOI_LUONG_VIDEO, fps=44100)
    clip = (
        ImageClip(file_anh)
        .with_duration(THOI_LUONG_VIDEO)
        .resized(lambda t: 1.0 + 0.04 * (t / THOI_LUONG_VIDEO))
        .cropped(width=1080, height=1920, x_center=570, y_center=1014)
        .with_audio(audio_im)
    )
    clip.write_videofile(
        file_mp4,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        logger=None,
    )
    clip.close()
    audio_im.close()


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


def chay_tu_dong():
    da_gui = tai_lich_su()
    chua_gui = [b for b in DANH_SACH_BAI if b["tuoi"] not in da_gui]

    # Nếu đã gửi hết danh sách thì quay vòng lại từ đầu
    if not chua_gui:
        chua_gui = list(DANH_SACH_BAI)
        da_gui.clear()

    random.shuffle(chua_gui)
    so_luong_gui = min(3, len(chua_gui))
    da_gui_moi = False

    for i in range(so_luong_gui):
        bai = chua_gui[i]
        file_mp4 = f"tuoi_{i + 1}.mp4"
        try:
            dung_video_tuoi(bai, file_mp4)
            caption = f"✨ {bai['tuoi']} — Các bạn thấy thế nào?"
            if gui_video_telegram(file_mp4, caption):
                da_gui.add(bai["tuoi"])
                da_gui_moi = True
                print(f"Đã gửi video: {bai['tuoi']}")
        except Exception as e:
            print(f"Lỗi dựng video {bai['tuoi']}:", e)

    if da_gui_moi:
        luu_lich_su(da_gui)


if __name__ == "__main__":
    chay_tu_dong()
