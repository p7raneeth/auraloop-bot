"""
Seed script to populate the database with sample salon data.
Run with: python seed_data.py
"""

import asyncio
import uuid

from sqlalchemy import text
from database import async_session, init_db
from models.salon import Branch, Service, SubService, Stylist, StylistService


# ──────────────────────────────────────────────
# SAMPLE DATA — customize to your salon chain
# ──────────────────────────────────────────────

SERVICES = [
    {
        "name": "Hair Care",
        "description": "Complete hair care services including cuts, styling, and treatments",
        "sub_services": [
            {"name": "Haircut (Men)", "description": "Professional men's haircut", "duration": 30, "price": 300},
            {"name": "Haircut (Women)", "description": "Professional women's haircut", "duration": 45, "price": 500},
            {"name": "Hair Coloring", "description": "Full hair coloring with premium products", "duration": 90, "price": 1500},
            {"name": "Highlights", "description": "Partial or full highlights", "duration": 120, "price": 2000},
            {"name": "Hair Spa", "description": "Deep conditioning and scalp treatment", "duration": 60, "price": 800},
            {"name": "Keratin Treatment", "description": "Smoothing keratin treatment", "duration": 150, "price": 3500},
            {"name": "Blow Dry & Styling", "description": "Professional blow dry and styling", "duration": 30, "price": 400},
        ],
    },
    {
        "name": "Skin Care",
        "description": "Facials, clean-ups, and skin treatments",
        "sub_services": [
            {"name": "Basic Facial", "description": "Deep cleansing facial", "duration": 45, "price": 600},
            {"name": "Gold Facial", "description": "Premium gold facial for radiant skin", "duration": 60, "price": 1200},
            {"name": "Cleanup", "description": "Basic skin cleanup", "duration": 30, "price": 400},
            {"name": "De-Tan Treatment", "description": "Full face de-tan treatment", "duration": 45, "price": 700},
            {"name": "Anti-Aging Facial", "description": "Advanced anti-aging treatment", "duration": 75, "price": 2000},
        ],
    },
    {
        "name": "Nail Care",
        "description": "Manicure, pedicure, and nail art services",
        "sub_services": [
            {"name": "Classic Manicure", "description": "Basic manicure with nail shaping and polish", "duration": 30, "price": 350},
            {"name": "Classic Pedicure", "description": "Basic pedicure with foot care", "duration": 40, "price": 450},
            {"name": "Gel Nails", "description": "Long-lasting gel nail application", "duration": 60, "price": 800},
            {"name": "Nail Art", "description": "Custom nail art designs", "duration": 45, "price": 600},
            {"name": "Spa Manicure & Pedicure", "description": "Premium spa mani-pedi combo", "duration": 75, "price": 1200},
        ],
    },
    {
        "name": "Beard & Grooming",
        "description": "Beard styling, shaving, and grooming services",
        "sub_services": [
            {"name": "Beard Trim", "description": "Professional beard shaping and trim", "duration": 20, "price": 200},
            {"name": "Clean Shave", "description": "Traditional hot towel clean shave", "duration": 30, "price": 250},
            {"name": "Beard Coloring", "description": "Beard coloring and styling", "duration": 30, "price": 350},
            {"name": "Head Massage", "description": "Relaxing head and scalp massage", "duration": 20, "price": 300},
        ],
    },
    {
        "name": "Makeup",
        "description": "Professional makeup services for all occasions",
        "sub_services": [
            {"name": "Party Makeup", "description": "Glamorous party look", "duration": 60, "price": 1500},
            {"name": "Bridal Makeup", "description": "Complete bridal makeup package", "duration": 120, "price": 5000},
            {"name": "Engagement Makeup", "description": "Special engagement look", "duration": 90, "price": 3000},
            {"name": "Eye Makeup", "description": "Professional eye makeup only", "duration": 30, "price": 500},
        ],
    },
]

BRANCHES = [
    {
        "name": "Glamour Studio - Banjara Hills",
        "address": "Road No. 12, Banjara Hills",
        "city": "Hyderabad",
        "phone": "+914023456789",
        "opening_time": "09:00",
        "closing_time": "21:00",
        "stylists": [
            {"name": "Priya Sharma", "phone": "+919876543001", "specialization": "Hair Coloring & Styling", "experience": 8},
            {"name": "Rahul Verma", "phone": "+919876543002", "specialization": "Men's Grooming & Beard", "experience": 5},
            {"name": "Anita Desai", "phone": "+919876543003", "specialization": "Bridal Makeup & Skin Care", "experience": 10},
            {"name": "Vikram Singh", "phone": "+919876543004", "specialization": "Haircuts & Keratin", "experience": 6},
        ],
    },
    {
        "name": "Glamour Studio - Jubilee Hills",
        "address": "Jubilee Hills Check Post, Road No. 36",
        "city": "Hyderabad",
        "phone": "+914023456790",
        "opening_time": "09:00",
        "closing_time": "21:00",
        "stylists": [
            {"name": "Neha Kapoor", "phone": "+919876543005", "specialization": "Hair Spa & Treatments", "experience": 7},
            {"name": "Arjun Reddy", "phone": "+919876543006", "specialization": "Men's Haircuts & Styling", "experience": 4},
            {"name": "Divya Nair", "phone": "+919876543007", "specialization": "Nail Art & Skin Care", "experience": 6},
        ],
    },
    {
        "name": "Glamour Studio - Madhapur",
        "address": "Hitech City Road, Madhapur",
        "city": "Hyderabad",
        "phone": "+914023456791",
        "opening_time": "10:00",
        "closing_time": "22:00",
        "stylists": [
            {"name": "Sanya Malhotra", "phone": "+919876543008", "specialization": "Makeup & Facials", "experience": 9},
            {"name": "Karan Mehta", "phone": "+919876543009", "specialization": "Hair Coloring & Cuts", "experience": 5},
            {"name": "Pooja Rao", "phone": "+919876543010", "specialization": "Nail Care & Pedicure", "experience": 3},
            {"name": "Ravi Kumar", "phone": "+919876543011", "specialization": "Men's Grooming", "experience": 7},
        ],
    },
]


async def seed():
    await init_db()

    async with async_session() as db:
        # Check if data already exists
        result = await db.execute(text("SELECT COUNT(*) FROM services"))
        count = result.scalar()
        if count > 0:
            print("Database already seeded. Skipping.")
            return

        print("Seeding database...")

        # Create services and sub-services
        all_sub_service_ids = []
        for svc_data in SERVICES:
            service = Service(
                name=svc_data["name"],
                description=svc_data["description"],
            )
            db.add(service)
            await db.flush()  # Get the ID

            for ss_data in svc_data["sub_services"]:
                sub_service = SubService(
                    service_id=service.id,
                    name=ss_data["name"],
                    description=ss_data["description"],
                    duration_minutes=ss_data["duration"],
                    price=ss_data["price"],
                )
                db.add(sub_service)
                await db.flush()
                all_sub_service_ids.append(sub_service.id)

            print(f"  ✓ Service: {svc_data['name']} ({len(svc_data['sub_services'])} sub-services)")

        # Create branches and stylists
        for branch_data in BRANCHES:
            branch = Branch(
                name=branch_data["name"],
                address=branch_data["address"],
                city=branch_data["city"],
                phone=branch_data["phone"],
                opening_time=branch_data["opening_time"],
                closing_time=branch_data["closing_time"],
            )
            db.add(branch)
            await db.flush()

            for stylist_data in branch_data["stylists"]:
                stylist = Stylist(
                    branch_id=branch.id,
                    name=stylist_data["name"],
                    phone=stylist_data["phone"],
                    specialization=stylist_data["specialization"],
                    experience_years=stylist_data["experience"],
                )
                db.add(stylist)
                await db.flush()

                # Link stylist to all sub-services (simplified — in production
                # you'd map specific services to specific stylists)
                for ss_id in all_sub_service_ids:
                    link = StylistService(
                        stylist_id=stylist.id, sub_service_id=ss_id
                    )
                    db.add(link)

            print(f"  ✓ Branch: {branch_data['name']} ({len(branch_data['stylists'])} stylists)")

        await db.commit()
        print("\n✅ Database seeded successfully!")


if __name__ == "__main__":
    asyncio.run(seed())
