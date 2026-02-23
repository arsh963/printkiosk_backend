from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import random
import time
import uuid
from PyPDF2 import PdfReader

app = Flask(__name__)
CORS(app)

# ===============================
# CONFIG
# ===============================

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

BW_PRICE_PER_PAGE = 2
COLOR_PRICE_PER_PAGE = 5

# In-memory database
orders_db = {}

# ===============================
# CREATE ORDER
# ===============================
@app.route("/create-order", methods=["POST"])
def create_order():

    uploaded_files = request.files.getlist("files[]")

    if not uploaded_files:
        return jsonify({"error": "No files uploaded"}), 400

    order_files = []
    total_price = 0

    for i, file in enumerate(uploaded_files):

        filepath = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(filepath)

        try:
            reader = PdfReader(filepath)
            pages = len(reader.pages)
        except:
            return jsonify({"error": f"Invalid PDF: {file.filename}"}), 400

        copies = int(request.form.get(f"copies[{i}]", 1))
        color = request.form.get(f"color[{i}]", "false") == "true"

        price_per_page = COLOR_PRICE_PER_PAGE if color else BW_PRICE_PER_PAGE
        file_price = pages * copies * price_per_page
        total_price += file_price

        order_files.append({
            "filename": file.filename,
            "pages": pages,
            "copies": copies,
            "color": color,
            "price_per_page": price_per_page,
            "file_price": file_price
        })

    otp = str(random.randint(1000, 9999))
    order_id = str(uuid.uuid4())[:8]

    orders_db[otp] = {
        "order_id": order_id,
        "otp": otp,
        "files": order_files,
        "total_price": total_price,
        "printed": False,
        "created_at": time.time()
    }

    return jsonify({
        "order_id": order_id,
        "otp": otp,
        "files": order_files,
        "total_price": total_price
    })

# ===============================
# GET ORDER BY OTP (KIOSK)
# ===============================
@app.route("/order/<otp>", methods=["GET"])
def get_order(otp):

    order = orders_db.get(otp)

    if not order:
        return jsonify({"error": "Invalid OTP"}), 404

    if order["printed"]:
        return jsonify({"error": "Already Printed"}), 400

    return jsonify(order)

# ===============================
# MARK AS PRINTED
# ===============================
@app.route("/mark-printed/<otp>", methods=["POST"])
def mark_printed(otp):

    order = orders_db.get(otp)

    if not order:
        return jsonify({"error": "Invalid OTP"}), 404

    order["printed"] = True

    return jsonify({"status": "Printed Successfully"})

# ===============================
# GET ALL ORDERS (FOR APP)
# ===============================
@app.route("/all-orders", methods=["GET"])
def get_all_orders():

    return jsonify(list(orders_db.values()))

# ===============================
# RUN SERVER
# ===============================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)