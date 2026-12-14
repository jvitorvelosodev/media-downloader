from PIL import Image, ImageDraw

S = 256
im = Image.new("RGBA", (S, S), (5, 5, 5, 255))
d = ImageDraw.Draw(im)
# Outer technical frame and orange accent ring.
d.rounded_rectangle((13, 13, 243, 243), radius=48, fill=(12, 12, 12, 255), outline=(70, 70, 70, 255), width=5)
d.arc((43, 43, 213, 213), start=205, end=515, fill=(255, 90, 31, 255), width=15)
d.arc((57, 57, 199, 199), start=25, end=160, fill=(183, 213, 49, 255), width=8)
# Play mark.
d.polygon([(105, 83), (105, 173), (177, 128)], fill=(245, 245, 242, 255))
# Tiny node marks echo the app's visual language.
d.ellipse((29, 111, 43, 125), fill=(255, 181, 46, 255))
d.ellipse((212, 177, 226, 191), fill=(183, 213, 49, 255))
im.save("app_icon.ico", sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
