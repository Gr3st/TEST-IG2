from flask import Flask, request, jsonify
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import io
import base64
import requests

app = Flask(__name__)

# Endpoint 1: Generate image with text and return base64 PNG
@app.route('/generate-text-image', methods=['POST'])
def generate_text_image():
    data = request.json or {}

    headline = data.get("headline", "")
    hook = data.get("hook", "")
    cta = data.get("cta", "")

    img = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    try:
        font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
        font_medium = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
    except:
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()

    draw.text((256, 100), headline[:40], fill=(255, 255, 255, 255), font=font_large, anchor="mm")
    draw.text((256, 180), hook[:60], fill=(200, 200, 255, 200), font=font_medium, anchor="mm")
    draw.text((256, 380), cta[:50], fill=(0, 255, 200, 255), font=font_medium, anchor="mm")

    output = io.BytesIO()
    img.save(output, format='PNG')
    output.seek(0)
    img_bytes = output.read()
    img_base64 = base64.b64encode(img_bytes).decode('utf-8')

    return jsonify({'text_image_base64': img_base64})

# Endpoint 2: Composite images from Dropbox URLs and return base64 JPEG
@app.route('/composite-image', methods=['POST'])
def composite_image():
    data = request.json or {}

    def download_from_dropbox(dropbox_link):
        url = dropbox_link.replace('?dl=0', '?dl=1')
        response = requests.get(url)
        return Image.open(io.BytesIO(response.content))

    bg_url = data.get("bg_url", "")
    elements_url = data.get("elements_url", "")
    text_url = data.get("text_url", "")

    if not (bg_url and elements_url and text_url):
        return jsonify({'error': 'Missing one or more image URLs'}), 400

    bg = download_from_dropbox(bg_url)
    elements = download_from_dropbox(elements_url)
    text = download_from_dropbox(text_url)

    bg_final = bg.resize((1080, 1350), Image.Resampling.LANCZOS)
    elements_resized = elements.resize((800, 800), Image.Resampling.LANCZOS)
    text_resized = text.resize((950, 600), Image.Resampling.LANCZOS)

    final_img = Image.new('RGBA', (1080, 1350), (0, 0, 0, 0))
    final_img.paste(bg_final, (0, 0))

    shadow = Image.new('RGBA', elements_resized.size, (0, 0, 0, 0))
    shadow.paste(elements_resized, (0, 0), elements_resized)
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=3))
    final_img.paste(shadow, (140, 250), shadow)
    final_img.paste(elements_resized, (140, 250), elements_resized)

    text_shadow = Image.new('RGBA', text_resized.size, (0, 0, 0, 0))
    text_shadow.paste(text_resized, (0, 0), text_resized)
    text_shadow = text_shadow.filter(ImageFilter.GaussianBlur(radius=2))
    final_img.paste(text_shadow, (65, 700), text_shadow)
    final_img.paste(text_resized, (65, 700), text_resized)

    final_img = final_img.convert('RGB')

    output = io.BytesIO()
    final_img.save(output, format='JPEG', quality=95)
    output.seek(0)

    img_bytes = output.read()
    img_base64 = base64.b64encode(img_bytes).decode('utf-8')

    return jsonify({'composite_image_base64': img_base64})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
