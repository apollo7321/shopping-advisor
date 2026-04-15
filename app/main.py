from contextlib import asynccontextmanager
from typing import Any, cast

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from sqlmodel import func, select

from app.database import SessionDep, create_db_and_tables
from app.models import Certification, Product, ProductGroup
from app.routes import groups, products
from app.templates import templates
from app.utils import format_price, format_price_per_100, price_per_100_label


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(title="Shopping Advisor", lifespan=lifespan)

# Jinja2 globals für Templates
# cast() nötig: Jinja2-Stubs annotieren env.globals mit zu engem Typ
jinja_globals = cast(dict[str, Any], templates.env.globals)
jinja_globals["cert_classes"] = {
    "konventionell": "bg-gray-100 text-gray-600 border border-gray-300",
    "EU-Bio": "bg-green-100 text-green-700 border border-green-300",
    "Demeter": "bg-emerald-700 text-white border border-emerald-800",
    "Bioland": "bg-green-600 text-white border border-green-700",
    "Naturland": "bg-teal-600 text-white border border-teal-700",
    "Fairtrade": "bg-amber-500 text-white border border-amber-600",
}
jinja_globals["price_per_100_label"] = price_per_100_label
jinja_globals["format_price"] = format_price
jinja_globals["format_price_per_100"] = format_price_per_100

app.include_router(products.router)
app.include_router(groups.router)


@app.get("/", response_class=HTMLResponse)
def index(request: Request, session: SessionDep):
    # SQLModel annotiert Felder als Python-Typen; zur Laufzeit sind es
    # SQLAlchemy-Column-Ausdrücke. Bekannte Limitation, daher type: ignore.
    total_products = session.exec(select(func.count(Product.id))).one()  # type: ignore
    total_groups = session.exec(select(func.count(ProductGroup.id))).one()  # type: ignore
    recent_products = session.exec(
        select(Product).order_by(Product.created_at.desc()).limit(5)  # type: ignore
    ).all()

    avg_bio_ppu = session.exec(
        select(func.avg(Product.price_per_100)).where(
            Product.certification != Certification.CONVENTIONAL,
            Product.price_per_100.is_not(None),  # type: ignore
        )
    ).one()

    avg_conv_ppu = session.exec(
        select(func.avg(Product.price_per_100)).where(
            Product.certification == Certification.CONVENTIONAL,
            Product.price_per_100.is_not(None),  # type: ignore
        )
    ).one()

    price_diff_pct = None
    if avg_bio_ppu and avg_conv_ppu:
        price_diff_pct = round((avg_bio_ppu - avg_conv_ppu) / avg_conv_ppu * 100, 1)

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "total_products": total_products,
            "total_groups": total_groups,
            "recent_products": recent_products,
            "avg_bio_ppu": avg_bio_ppu,
            "avg_conv_ppu": avg_conv_ppu,
            "price_diff_pct": price_diff_pct,
        },
    )
