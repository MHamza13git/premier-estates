"""
Seed the database with FAKE demo data.

    python manage.py seed_data          # add demo data (skips if listings exist)
    python manage.py seed_data --flush  # delete existing demo data first

Every name, phone number, email and address created here is fictional.
Phone numbers use the reserved 555-01xx range and emails use example.com.
Images are simple illustrations generated locally with Pillow.
"""
import io
import random
from decimal import Decimal

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image, ImageDraw, ImageFilter

from listings.models import Agent, Inquiry, Property, PropertyImage, SiteSettings

W, H = 1200, 800

AGENTS = [
    {
        "name": "Ava Sterling",
        "phone": "+1 555 0101",
        "email": "ava.sterling@example.com",
        "bio": "Ava specialises in family homes and first-time buyers. She loves helping clients find a place that fits both their budget and their lifestyle.",
        "color": (46, 71, 120),
    },
    {
        "name": "Marcus Vale",
        "phone": "+1 555 0102",
        "email": "marcus.vale@example.com",
        "bio": "Marcus focuses on city apartments and rental properties, with a sharp eye for great value in growing neighborhoods.",
        "color": (26, 47, 87),
    },
    {
        "name": "Nina Holloway",
        "phone": "+1 555 0103",
        "email": "nina.holloway@example.com",
        "bio": "Nina handles commercial spaces and land plots, guiding investors and business owners through every step of the deal.",
        "color": (60, 52, 40),
    },
]

CITIES = {
    "Austin": ["Maple Heights", "Riverbend", "Cedar Park"],
    "Denver": ["Highland View", "Pine Ridge", "Union Square"],
    "Seattle": ["Lakeside", "Harbor Point", "Green Lake"],
    "Miami": ["Bayfront", "Palm Grove", "Coral Bay"],
    "Chicago": ["Northshore", "West Loop", "Oak Terrace"],
}

STREETS = ["Example Avenue", "Sample Street", "Placeholder Lane", "Demo Boulevard", "Mockingbird Way", "Fictional Drive"]

# (title, type, listing, price, beds, baths, sqft, year, featured)
LISTINGS = [
    ("Modern Family Home with Garden", "house", "sale", 685000, 4, 3, 2650, 2018, True),
    ("Bright Downtown Loft Apartment", "apartment", "rent", 2400, 2, 2, 1100, 2015, True),
    ("Lakeview Villa with Private Dock", "house", "sale", 1250000, 5, 4, 4100, 2020, True),
    ("Cozy Studio Near the Park", "apartment", "rent", 1350, 1, 1, 540, 2008, False),
    ("Prime Corner Retail Space", "commercial", "rent", 6800, 0, 2, 3200, 2012, False),
    ("Residential Plot in Gated Community", "plot", "sale", 145000, 0, 0, 5400, None, False),
    ("Elegant Penthouse with Skyline Views", "apartment", "sale", 940000, 3, 3, 2200, 2021, True),
    ("Charming Craftsman Bungalow", "house", "sale", 459000, 3, 2, 1750, 1998, False),
    ("Spacious Townhouse Close to Schools", "house", "rent", 3200, 3, 3, 1950, 2011, False),
    ("Open-Plan Office Floor", "commercial", "sale", 1750000, 0, 4, 8600, 2016, True),
    ("Waterfront Building Plot", "plot", "sale", 310000, 0, 0, 9800, None, False),
    ("Sunny Two-Bedroom Condo", "apartment", "sale", 385000, 2, 2, 1180, 2013, False),
    ("Contemporary Smart Home", "house", "sale", 820000, 4, 4, 3100, 2022, True),
    ("Furnished Apartment with Balcony", "apartment", "rent", 1950, 2, 1, 950, 2010, False),
    ("Warehouse and Showroom Unit", "commercial", "rent", 9500, 0, 2, 12000, 2005, False),
    ("Classic Brick Home on Quiet Street", "house", "sale", 545000, 4, 2, 2300, 1989, False),
    ("Garden-Level Apartment", "apartment", "rent", 1650, 1, 1, 720, 2003, False),
    ("Hillside Plot with Open Views", "plot", "sale", 98000, 0, 0, 7200, None, False),
]

DESCRIPTIONS = {
    "house": [
        "Welcome to this beautifully maintained home set on a quiet, tree-lined street. The open-plan living and dining area is filled with natural light and flows onto a private backyard that is perfect for weekend barbecues.",
        "The kitchen features stone countertops, a large island and modern appliances. Upstairs, the primary suite offers a walk-in closet and a spa-style bathroom, while the additional bedrooms are generous and bright.",
        "Close to schools, parks, shopping and public transport. A wonderful opportunity for families looking for comfort and convenience.",
    ],
    "apartment": [
        "A stylish apartment in a well-managed building with secure entry and an elevator. Large windows bring in plenty of light and frame lovely city views.",
        "The modern kitchen opens to a comfortable living area, and the bedrooms are quiet and well-proportioned. In-unit laundry and dedicated storage add everyday convenience.",
        "Cafes, restaurants, gyms and transit are all within walking distance. Ideal for professionals and couples.",
    ],
    "plot": [
        "A level, ready-to-build plot in a sought-after location with road access and utilities nearby. Clear boundaries and a regular shape make planning simple.",
        "Perfect for building your dream home or as a long-term investment in a growing area.",
        "Documents are in order and the agent can arrange a site visit at your convenience.",
    ],
    "commercial": [
        "A versatile commercial property in a high-visibility location with strong foot and vehicle traffic. The flexible floor plan suits retail, office or showroom use.",
        "Features include ample parking, accessible entrances, modern lighting and climate control throughout.",
        "An excellent opportunity for growing businesses or investors seeking steady returns.",
    ],
}

PALETTES = [
    {"sky": ((135, 180, 230), (225, 238, 250)), "wall": (238, 228, 210), "roof": (90, 60, 50), "ground": (110, 160, 90)},
    {"sky": ((250, 180, 140), (255, 230, 200)), "wall": (245, 245, 240), "roof": (40, 50, 70), "ground": (120, 150, 90)},
    {"sky": ((100, 140, 200), (200, 220, 245)), "wall": (200, 170, 140), "roof": (70, 40, 35), "ground": (95, 140, 80)},
    {"sky": ((160, 200, 230), (240, 245, 250)), "wall": (225, 215, 200), "roof": (15, 31, 61), "ground": (130, 170, 100)},
]


# ---------------------------------------------------------------------------
# Image generation helpers
# ---------------------------------------------------------------------------
def gradient(size, top, bottom):
    w, h = size
    img = Image.new("RGB", size, top)
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(h - 1, 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (w, y)], fill=color)
    return img


def shade(color, factor):
    return tuple(max(0, min(255, int(c * factor))) for c in color)


def draw_sky_and_ground(pal, horizon=560):
    img = gradient((W, H), *pal["sky"])
    d = ImageDraw.Draw(img)
    # soft clouds
    for _ in range(4):
        cx, cy = random.randint(0, W), random.randint(60, 260)
        for k in range(5):
            r = random.randint(35, 70)
            d.ellipse([cx + k * 45 - r, cy - r // 2, cx + k * 45 + r, cy + r // 2], fill=(255, 255, 255))
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    d = ImageDraw.Draw(img)
    d.rectangle([0, horizon, W, H], fill=pal["ground"])
    d.rectangle([0, horizon, W, horizon + 8], fill=shade(pal["ground"], 0.85))
    return img, d


def window(d, x, y, w, h, frame=(255, 255, 255)):
    d.rectangle([x, y, x + w, y + h], fill=frame)
    d.rectangle([x + 5, y + 5, x + w - 5, y + h - 5], fill=(150, 190, 225))
    d.line([x + w // 2, y + 5, x + w // 2, y + h - 5], fill=frame, width=4)
    d.line([x + 5, y + h // 2, x + w - 5, y + h // 2], fill=frame, width=4)


def tree(d, x, base):
    d.rectangle([x - 8, base - 70, x + 8, base], fill=(100, 70, 45))
    d.ellipse([x - 55, base - 190, x + 55, base - 60], fill=(70, 130, 70))
    d.ellipse([x - 40, base - 220, x + 40, base - 120], fill=(85, 150, 80))


def scene_house(pal):
    img, d = draw_sky_and_ground(pal)
    base = 600
    x0, x1 = 300 + random.randint(-60, 60), 900 + random.randint(-60, 60)
    wall = pal["wall"]
    d.rectangle([x0, 330, x1, base], fill=wall)
    d.rectangle([x0, 330, x0 + 14, base], fill=shade(wall, 0.9))
    d.polygon([(x0 - 40, 335), ((x0 + x1) // 2, 170), (x1 + 40, 335)], fill=pal["roof"])
    d.rectangle([x1 - 120, 180, x1 - 80, 260], fill=shade(pal["roof"], 1.3))  # chimney
    door_x = (x0 + x1) // 2 - 40
    d.rectangle([door_x, 450, door_x + 80, base], fill=(15, 31, 61))
    d.ellipse([door_x + 58, 520, door_x + 68, 530], fill=(201, 161, 74))
    window(d, x0 + 50, 390, 110, 100)
    window(d, x1 - 160, 390, 110, 100)
    d.rectangle([door_x - 30, base, door_x + 110, base + 14], fill=(200, 195, 185))
    tree(d, 140, base + 20)
    tree(d, 1080, base + 30)
    d.polygon([(door_x, base + 14), (door_x + 80, base + 14), (door_x + 160, H), (door_x - 80, H)], fill=(210, 200, 180))
    return img


def scene_apartment(pal):
    img, d = draw_sky_and_ground(pal, horizon=640)
    for i, (bx, bw, top) in enumerate([(80, 260, 220), (380, 320, 90), (740, 280, 180)]):
        color = shade(pal["wall"], 0.75 + 0.12 * i)
        d.rectangle([bx, top, bx + bw, 660], fill=color)
        for wy in range(top + 30, 620, 62):
            for wx in range(bx + 25, bx + bw - 45, 58):
                lit = random.random() > 0.35
                d.rectangle([wx, wy, wx + 36, wy + 40], fill=(255, 225, 150) if lit else (140, 175, 210))
        d.rectangle([bx, top - 12, bx + bw, top], fill=shade(color, 0.7))
    tree(d, 1090, 680)
    return img


def scene_plot(pal):
    img, d = draw_sky_and_ground(pal, horizon=430)
    # hills
    d.ellipse([-200, 360, 600, 620], fill=shade(pal["ground"], 0.8))
    d.ellipse([500, 340, 1500, 640], fill=shade(pal["ground"], 0.9))
    d.rectangle([0, 470, W, H], fill=pal["ground"])
    # fence posts and plot boundary
    for x in range(100, 1120, 70):
        d.rectangle([x, 560, x + 10, 640], fill=(140, 105, 70))
    d.line([100, 580, 1110, 580], fill=(160, 120, 80), width=6)
    d.line([100, 615, 1110, 615], fill=(160, 120, 80), width=6)
    # sign board
    d.rectangle([540, 470, 550, 560], fill=(90, 70, 50))
    d.rectangle([470, 420, 620, 480], fill=(15, 31, 61))
    d.rectangle([480, 430, 610, 470], outline=(201, 161, 74), width=3)
    tree(d, 1050, 520)
    return img


def scene_commercial(pal):
    img, d = draw_sky_and_ground(pal, horizon=650)
    x0, x1, top = 250, 950, 120
    glass = (95, 135, 180)
    d.rectangle([x0, top, x1, 660], fill=glass)
    for x in range(x0, x1 + 1, 70):
        d.line([x, top, x, 660], fill=(225, 230, 240), width=5)
    for y in range(top, 661, 60):
        d.line([x0, y, x1, y], fill=(225, 230, 240), width=4)
    d.polygon([(x0, top), (x0 + 250, top), (x0, top + 300)], fill=(180, 205, 230))  # reflection
    d.rectangle([x0 - 20, top - 20, x1 + 20, top], fill=(15, 31, 61))
    d.rectangle([540, 540, 660, 660], fill=(15, 31, 61))
    d.rectangle([520, 500, 680, 530], fill=(201, 161, 74))
    tree(d, 140, 690)
    tree(d, 1070, 690)
    return img


def scene_interior(pal):
    wall = shade(pal["wall"], 1.05)
    img = gradient((W, H), wall, shade(wall, 0.9))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 560, W, H], fill=(170, 130, 95))  # wooden floor
    for x in range(0, W, 120):
        d.line([x, 560, x - 60, H], fill=(150, 112, 80), width=3)
    window(d, 760, 140, 300, 300)
    # sofa
    sofa = random.choice([(15, 31, 61), (90, 110, 100), (140, 90, 70)])
    d.rounded_rectangle([140, 400, 640, 600], radius=30, fill=sofa)
    d.rounded_rectangle([170, 440, 610, 530], radius=20, fill=shade(sofa, 1.25))
    d.rectangle([170, 600, 190, 630], fill=(60, 45, 35))
    d.rectangle([590, 600, 610, 630], fill=(60, 45, 35))
    # rug, table, lamp, art
    d.ellipse([200, 640, 760, 760], fill=(225, 215, 195))
    d.rectangle([330, 620, 560, 650], fill=(120, 85, 55))
    d.rectangle([700, 340, 708, 600], fill=(60, 60, 60))
    d.polygon([(660, 340), (748, 340), (725, 290), (683, 290)], fill=(201, 161, 74))
    d.rectangle([260, 170, 520, 330], fill=(255, 255, 255))
    d.rectangle([275, 185, 505, 315], fill=random.choice([(201, 161, 74), (46, 71, 120), (180, 120, 100)]))
    return img


SCENES = {
    "house": [scene_house, scene_interior, scene_interior],
    "apartment": [scene_apartment, scene_interior, scene_interior],
    "plot": [scene_plot, scene_plot],
    "commercial": [scene_commercial, scene_interior],
}


def to_jpeg(img, quality=82):
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
    return ContentFile(buf.getvalue())


def avatar(name, color):
    size = 400
    img = gradient((size, size), color, shade(color, 0.6))
    d = ImageDraw.Draw(img)
    # simple head-and-shoulders silhouette
    d.ellipse([130, 70, 270, 210], fill=(235, 220, 200))
    d.ellipse([60, 230, 340, 520], fill=(201, 161, 74))
    d.rectangle([180, 200, 220, 240], fill=(235, 220, 200))
    return to_jpeg(img, quality=85)


# ---------------------------------------------------------------------------
class Command(BaseCommand):
    help = "Seed the database with fake demo properties, agents and site settings."

    def add_arguments(self, parser):
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Delete existing properties, images, agents and inquiries first.",
        )
        parser.add_argument("--seed", type=int, default=42, help="Random seed.")

    @transaction.atomic
    def handle(self, *args, **opts):
        random.seed(opts["seed"])

        if hasattr(default_storage, "ensure_bucket"):  # Supabase Storage in use
            default_storage.ensure_bucket()
            self.stdout.write("Supabase Storage bucket ready")

        if opts["flush"]:
            self.stdout.write("Removing existing data...")
            for img in PropertyImage.objects.all():
                img.image.delete(save=False)
            for agent in Agent.objects.all():
                if agent.photo:
                    agent.photo.delete(save=False)
            Inquiry.objects.all().delete()
            Property.objects.all().delete()
            Agent.objects.all().delete()
        elif Property.objects.exists():
            self.stdout.write(
                self.style.WARNING(
                    "Properties already exist. Use --flush to replace them with fresh demo data."
                )
            )
            return

        site = SiteSettings.load()
        site.site_name = "Premier Estates"
        site.contact_email = "hello@example.com"
        site.contact_phone = "+1 555 0100"
        site.whatsapp_number = "+1 555 0100"
        site.address = "100 Example Avenue, Suite 1, Sample City"
        site.save()

        agents = []
        for data in AGENTS:
            agent = Agent(
                name=data["name"], phone=data["phone"], email=data["email"], bio=data["bio"]
            )
            slug = data["name"].lower().replace(" ", "-")
            agent.photo.save(f"{slug}.jpg", avatar(data["name"], data["color"]), save=False)
            agent.save()
            agents.append(agent)
        self.stdout.write(f"Created {len(agents)} agents")

        city_names = list(CITIES)
        for i, (title, ptype, ltype, price, beds, baths, sqft, year, featured) in enumerate(LISTINGS):
            city = city_names[i % len(city_names)]
            area = random.choice(CITIES[city])
            prop = Property.objects.create(
                title=title,
                description="\n\n".join(DESCRIPTIONS[ptype]),
                price=Decimal(price),
                property_type=ptype,
                listing_type=ltype,
                city=city,
                area=area,
                address=f"{random.randint(10, 990)} {random.choice(STREETS)}",
                bedrooms=beds,
                bathrooms=baths,
                area_sqft=sqft,
                year_built=year,
                agent=agents[i % len(agents)],
                is_featured=featured,
                is_available=True,
            )
            pal = random.choice(PALETTES)
            for order, scene in enumerate(SCENES[ptype]):
                PropertyImage.objects.create(
                    property=prop,
                    image=ContentFile(to_jpeg(scene(pal)).read(), name=f"{prop.slug}-{order + 1}.jpg"),
                    is_cover=(order == 0),
                    order=order,
                )
            self.stdout.write(f"  + {prop.title} ({city})")

        self.stdout.write(
            self.style.SUCCESS(
                f"Done: {len(LISTINGS)} fake properties across {len(city_names)} cities."
            )
        )
