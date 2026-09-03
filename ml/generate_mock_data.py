import json
import os
import random
import time

def generate_mock_data(output_dir="data"):
    os.makedirs(output_dir, exist_ok=True)
    
    meta_path = os.path.join(output_dir, "meta_Cell_Phones_and_Accessories_mock.jsonl")
    reviews_path = os.path.join(output_dir, "Cell_Phones_and_Accessories_mock.jsonl")
    
    # 1. Generate Product Metadata
    products = [
        {
            "parent_asin": "B08226XXXX",
            "title": "AdSmart Super Fast Charger 25W USB-C Adapter",
            "brand": "AdSmart",
            "category": ["Cell Phones & Accessories", "Accessories", "Chargers & Adapters"],
            "description": ["Super fast charging adapter for latest smartphones. Intelligent safety chip prevents overheating and short circuiting.", "Compatible with USB-C devices."],
            "price": "14.99",
            "average_rating": 4.5,
            "review_count": 8
        },
        {
            "parent_asin": "B07Z8XXXXX",
            "title": "ClearShield Tempered Glass Screen Protector (3-Pack)",
            "brand": "ClearShield",
            "category": ["Cell Phones & Accessories", "Accessories", "Screen Protectors"],
            "description": ["9H hardness tempered glass screen protector. High clarity and touch sensitive.", "Includes installation alignment frame."],
            "price": "9.99",
            "average_rating": 4.1,
            "review_count": 6
        },
        {
            "parent_asin": "B0991XXXXX",
            "title": "AeroCase Genuine Leather Wallet Folio Case",
            "brand": "AeroCase",
            "category": ["Cell Phones & Accessories", "Accessories", "Cases & Covers"],
            "description": ["Genuine cowhide leather case with card slots and cash pocket. Kickstand feature for viewing.", "RFID blocking material included."],
            "price": "29.99",
            "average_rating": 4.7,
            "review_count": 5
        },
        {
            "parent_asin": "B08H2XXXXX",
            "title": "EchoSound Wireless Noise Cancelling Earbuds",
            "brand": "EchoSound",
            "category": ["Cell Phones & Accessories", "Accessories", "Headsets & Headphones"],
            "description": ["Active noise cancelling wireless Bluetooth earbuds with 30-hour battery life.", "IPX7 waterproof rating and touch control."],
            "price": "49.99",
            "average_rating": 4.3,
            "review_count": 6
        },
        {
            "parent_asin": "B07W9XXXXX",
            "title": "PowerMax Magnetic Wireless Power Bank 10000mAh",
            "brand": "PowerMax",
            "category": ["Cell Phones & Accessories", "Accessories", "Power Banks"],
            "description": ["15W magnetic wireless portable charger. Features strong magnets and LED battery display.", "Foldable kickstand built-in."],
            "price": "39.99",
            "average_rating": 3.8,
            "review_count": 5
        }
    ]
    
    with open(meta_path, "w") as f:
        for p in products:
            f.write(json.dumps(p) + "\n")
            
    print(f"Generated metadata at {meta_path}")

    # 2. Generate Product Reviews
    users = [f"USER_{i:04d}" for i in range(1, 15)]
    
    reviews_templates = {
        "B08226XXXX": [
            ("I need a charger that doesn't overheat, and this charger is perfect. Highly recommend!", 5.0, "Doesn't overheat"),
            ("Charges my phone so quickly. Extremely happy with the purchase.", 5.0, "Super fast!"),
            ("A good charger, works fine and doesn't get too hot.", 4.0, "Solid charger"),
            ("It is compact and charges fast, but the cable could be longer.", 4.0, "Good speed"),
            ("Stopped working after 2 weeks. Disappointed.", 1.0, "Died quickly"),
            ("Works well with my Samsung Galaxy, very speedy charging.", 5.0, "Speedy charging"),
            ("Cheap and gets the job done. No complaints.", 4.0, "Decent value"),
            ("It works but it feels a bit warm. Hopefully it does not degrade the battery.", 3.0, "Okay charger")
        ],
        "B07Z8XXXXX": [
            ("Easy to install with the template. Crystal clear glass.", 5.0, "Perfect alignment"),
            ("Protects screen well, already saved my phone from one drop.", 5.0, "Saved my phone"),
            ("Edges did not stick properly, bubbles left.", 2.0, "Hard to install"),
            ("Good quality glass, touch response is great.", 4.0, "Highly responsive"),
            ("Nice screen protector, fits perfectly.", 4.0, "Perfect fit"),
            ("Scratched easily. Expected better durability.", 3.0, "Scratches easily")
        ],
        "B0991XXXXX": [
            ("Premium quality leather, smells great. The wallet features are super handy.", 5.0, "Gorgeous leather case"),
            ("Great folio case. Slots fit credit cards tightly. Protects the phone perfectly.", 5.0, "Excellent product"),
            ("Bulky but very protective. RFID card blocker works.", 4.0, "Thick but sturdy"),
            ("Beautiful design, fits my iPhone nicely.", 5.0, "Looks premium"),
            ("Stitching started coming loose after a month. Cheaply made.", 2.0, "Loose threads")
        ],
        "B08H2XXXXX": [
            ("Sound quality is excellent with deep bass. The ANC blocks out engine noise on my commute.", 5.0, "Impressive ANC and Bass"),
            ("Battery lasts forever. Bluetooth connects instantly.", 5.0, "Amazing battery"),
            ("Comfortable in the ear for long hours. Mic works fine on calls.", 4.0, "Very comfortable"),
            ("The touch control is a bit too sensitive. Otherwise great sound.", 4.0, "Good but touchy"),
            ("Left earbud stopped charging after a month.", 1.0, "Defective product"),
            ("ANC is okay, not as good as Bose, but great value for the price.", 4.0, "Good value")
        ],
        "B07W9XXXXX": [
            ("Charges my phone magnetically. Very convenient, no cords needed.", 5.0, "Very convenient"),
            ("Magnets are super strong. Holds phone securely.", 5.0, "Strong magnets"),
            ("Charges very slowly wirelessly. Gets quite hot while charging.", 2.0, "Slow and hot"),
            ("Good backup battery, gets me through the day.", 4.0, "Handy backup"),
            ("A bit heavy in the pocket, but capacity is true.", 3.0, "Heavy but good capacity")
        ]
    }
    
    reviews = []
    for asin, templates in reviews_templates.items():
        for text, rating, title in templates:
            user = random.choice(users)
            reviews.append({
                "reviewerID": user,
                "asin": asin,
                "reviewText": text,
                "overall": rating,
                "summary": title,
                "verified": random.choice([True, True, True, False]), # mostly verified
                "helpful_vote": random.randint(0, 10),
                "timestamp": int(time.time() * 1000) - random.randint(1000000, 100000000)
            })
            
    with open(reviews_path, "w") as f:
        for r in reviews:
            f.write(json.dumps(r) + "\n")
            
    print(f"Generated reviews at {reviews_path}. Total reviews: {len(reviews)}")

if __name__ == "__main__":
    generate_mock_data()
