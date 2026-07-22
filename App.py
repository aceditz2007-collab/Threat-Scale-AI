from flask import Flask
from flask import request
from flask import jsonify
from flask import render_template
from flask_cors import CORS

from PIL import Image

import easyocr
import numpy as np
import io
import re

from transformers import pipeline

# Create Flask App
app = Flask(__name__)

# Enable CORS
CORS(app)

# Load OCR Reader
reader = None

# Load AI Sentiment Model
sentiment_ai = pipeline(
    "sentiment-analysis")


# Home Route
@app.route("/")
def home():

    return render_template("index.html")


# Analyze Route
@app.route("/analyze", methods=["POST"])
def analyze_image():

    try:

        global reader

        if reader is None:
            reader = easyocr.Reader(['en'])

        # Check Image
        if "image" not in request.files:

            return jsonify({
                "success": False,
                "error": "No image uploaded"
            })

        # Get Image
        file = request.files["image"]

        # Open Image
        image = Image.open(
            io.BytesIO(file.read())
        ).convert("RGB")

        # Convert Image To Numpy Array
        image_np = np.array(image)

        # OCR Text Detection
        results = reader.readtext(
            image_np,
            detail=0)

        # Convert List To Text
        extracted_text = ""

        for item in results:

            extracted_text = extracted_text + item + " "

        extracted_text = extracted_text.lower()
        if extracted_text.strip() == "":
            return jsonify({
                "success": False,
                "error": "No readable text found in image."
            })

        # Pattern Detection

        urls = re.findall(r'https?://\S+|www\.\S+', extracted_text)

        emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', extracted_text)

        phones = re.findall(r'\b\d{10}\b', extracted_text)

        upi_ids = re.findall(r'[\w.-]+@(?:oksbi|okaxis|okhdfcbank|ybl|ibl|paytm)', extracted_text)

        amounts = re.findall(r'(?:₹|rs\.?|inr)\s?\d+', extracted_text, re.IGNORECASE)


        # Suspicious URL Shorteners

        shorteners = [

            "bit.ly",
            "tinyurl",
            "goo.gl",
            "t.co",
            "rb.gy",
            "is.gd"

        ]

        suspicious_url = False

        for url in urls:

            for site in shorteners:

                if site in url:

                    suspicious_url = True
        # Scam Keywords
        keywords = {
            "urgent": 20,
            "bank": 15,
            "verify": 15,
            "otp": 20,
            "password reset": 25,
            "enter password": 25,
            "click here": 20,
            "limited time": 15,
            "winner": 10,
            "account suspended": 30,
            "gift card": 15,
            "claim now": 20,
            "prize": 15,
            "free": 10,
            "bitcoin": 20,
            "investment": 15,
            "login": 15,
            "security alert": 25

        }
        keyword_score = 0
        pattern_score = 0
        score = 0
        found = []
        explanations = []

       # Pattern-based Risk Score

        if suspicious_url:
            pattern_score += 25

        elif len(urls) > 0:
            pattern_score += 10

        if len(phones) > 0:
            pattern_score += 10

        if len(emails) > 0:
            pattern_score += 10

        if len(upi_ids) > 0:
            pattern_score += 20

        if len(amounts) > 0:
            pattern_score += 10 

        
        # Check Keywords
        for word in keywords:

            if word in extracted_text:

                found.append(word)

                keyword_score += keywords[word]

                if word == "otp":
                    explanations.append("OTP request detected. Genuine companies never ask for OTPs.")

                elif word == "login":
                    explanations.append("Login credentials are being requested.")

                elif word == "security alert":
                    explanations.append("Message creates fear using a fake security warning.")

                elif word == "click here":
                    explanations.append("Suspicious link invitation detected.")

                elif word == "verify":
                    explanations.append("Message asks the user to verify account details.")

                elif word == "urgent":
                    explanations.append("Urgent language is used to pressure the victim.")

                elif word == "bank":
                    explanations.append("Message claims to be related to banking services.")

                elif word == "bitcoin":
                    explanations.append("Cryptocurrency investment offer detected.")

                elif word == "investment":
                    explanations.append("High-return investment offer detected.")

                elif word == "free":
                    explanations.append("Free offer used as bait.")

                elif word == "winner":
                    explanations.append("Prize or lottery claim detected.")

                elif word == "claim now":
                    explanations.append("Immediate prize claim request detected.")

                elif word == "gift card":
                    explanations.append("Gift card related scam detected.")

                elif word == "limited time":
                    explanations.append("Limited time pressure tactic detected.")

                elif word == "password reset":
                    explanations.append("Password reset request detected.")

                elif word == "enter password":
                    explanations.append("Password entry request detected.")

                elif word == "account suspended":
                    explanations.append("Fake account suspension warning detected.")

                elif word == "prize":
                    explanations.append("Prize claim message detected.")


        # Final Risk Score
        score = keyword_score + pattern_score

        if score > 100:
            score = 100

                 
        # Threat Level
        if score >= 60:
            level = "High"
            msg = "High risk scam detected"

            grade = "Dangerous"

        elif score >= 25:

            level = "Medium"
            msg = "Suspicious activity detected"
            grade = "Suspicious"

        else:

            level = "Low"
            msg = "Looks mostly safe"
            grade = "Safe"

        # Threat Color
        if level == "High":
            clr = "high"

        elif level == "Medium":
            clr = "medium"

        else:
            clr = "low"

        bar_clr = clr

        # AI Sentiment Check
        ai_result = sentiment_ai(extracted_text)

        ai_label = ai_result[0]["label"]

        if ai_label == "NEGATIVE":
             ai_label = "Negative Tone"

        elif ai_label == "POSITIVE":
            ai_label = "Positive Tone"

        ai_score = round(ai_result[0]["score"] * 100, 2)

        if ai_score >= 90:
            confidence_level = "Very High"

        elif ai_score >= 75:
            confidence_level = "High"

        elif ai_score >= 60:
            confidence_level = "Medium"

        else:
            confidence_level = "Low"

        urgency_words = [
            "urgent",
            "immediately",
            "within 24 hours",
            "limited time",
            "act now",
            "today only",
            "expired",
            "account suspended"
        ]

        # Initialize first
        urgency_score = 0

        for word in urgency_words:

            if word in extracted_text:
                urgency_score += 1
        
        # Emotion Detection
        emotions = []

        if "urgent" in extracted_text:

            emotions.append("Urgency")

        if ("winner" in extracted_text or 
            "prize" in extracted_text or 
            "free" in extracted_text or 
            "gift card" in extracted_text):

            emotions.append("Excitement")

        if "verify" in extracted_text:

            emotions.append("Trust Bait")

        if ("bitcoin" in extracted_text or 
            "investment" in extracted_text):
            
            emotions.append("Financial Temptation")

        if "otp" in extracted_text:

            emotions.append("Fear")

        if "security alert" in extracted_text:

            emotions.append("Panic")

        if "login" in extracted_text:

            emotions.append("Urgency")

        if "account suspended" in extracted_text:

            emotions.append("Fear")

        if len(emotions) == 0:
            emotions.append("No Emotional Manipulation")

        if len(found) == 0:
            found.append("No Scam Keywords")

        if len(explanations) == 0:
            explanations.append("No major scam indicators were detected.")


        # AI Safety Recommendations
        recommendations = []

        if "otp" in found:
            recommendations.append("Never share your OTP with anyone.")

        if "click here" in found:
            recommendations.append("Avoid clicking unknown or suspicious links.")

        if "login" in found:
            recommendations.append("Verify the website before entering your login credentials.")

        if "bank" in found:
            recommendations.append("Contact your bank using the official customer care number.")

        if "security alert" in found:
            recommendations.append("Check your account only through the official website or app.")

        if "bitcoin" in found or "investment" in found:
            recommendations.append("Avoid guaranteed-return investment schemes.")

        if score >= 60:
            recommendations.append("Report this message to the Cyber Crime Helpline (1930).")

        if len(recommendations) == 0:
            recommendations.append("No major scam indicators detected. Continue to stay alert.")


       # Threat Intelligence

        attack_method = "General Scam"
        primary_target = "General User"
        psychological_trigger = "Unknown"
        

        if "otp" in found:

            attack_method = "Credential Theft"
            primary_target = "Bank Account"
            psychological_trigger = "Fear"

        elif "bitcoin" in found or "investment" in found:

            attack_method = "Investment Fraud"
            primary_target = "Financial Assets"
            psychological_trigger = "Greed"

        elif "click here" in found:

            attack_method = "Phishing"
            primary_target = "Personal Information"

            psychological_trigger = "Urgency"

        elif "gift card" in found:

            attack_method = "Gift Card Scam"

            primary_target = "Money"
            psychological_trigger = "Excitement"

        elif "winner" in found or "prize" in found:

            attack_method = "Lottery Scam"
            primary_target = "Money"
            psychological_trigger = "Excitement"

        elif "password reset" in found or "enter password" in found:

            attack_method = "Credential Theft"

            primary_target = "Account Password"
            psychological_trigger = "Fear"

        elif "bank" in found:

            attack_method = "Banking Phishing"
            primary_target = "Bank Account"

            psychological_trigger = "Trust"

        # AI Security Analysis

        analysis = "No significant cyber threat detected."

        if score >= 60 or urgency_score >= 2:

            analysis = (
                "This message contains multiple scam indicators. "
                "It appears to be an attempt to manipulate the user "
                "into revealing sensitive information or money. "
                "Avoid responding and verify using official sources."
            )

        elif score >= 25 or urgency_score == 1:

            analysis = (
                "Some suspicious patterns were detected. "
                "Verify the sender before taking any action."
            )

        else:

            analysis = (
                "No major scam indicators were detected. "
                "However, always remain cautious while sharing personal information."
            )

        # AI Threat Summary

        summary = (
            f"ThreatScale AI detected a {level.lower()} risk message "
            f"with a scam probability of {score}%. "
            f"The message appears to be a {attack_method.lower()} "
            f"targeting {primary_target.lower()} using "
            f"{psychological_trigger.lower()} tactics.")

        # Final Output
        return render_template(
            "dashboard.html",

            level=level,
            msg=msg,
            grade=grade,
            score=score,

            clr=clr,
            bar_clr=bar_clr,

            found=found,

            ai_label=ai_label,
            ai_score=ai_score,
            confidence_level=confidence_level,

            explanations=explanations,
            recommendations=recommendations,

            urgency_score=urgency_score,
            attack_method=attack_method,
            primary_target=primary_target,
            psychological_trigger=psychological_trigger,

            analysis=analysis,
            summary=summary,

            emotions=emotions,
            extracted_text=extracted_text
        )
    except Exception as e:

        return jsonify({

            "success": False,
            "error": str(e)

        })


# Run App
if __name__ == "__main__":

    app.run(debug=True)if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)