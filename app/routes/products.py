from datetime import date
from typing import Annotated, Optional

from fastapi import APIRouter, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import select

from app.database import SessionDep
from app.models import Certification, Product, ProductGroup, QuantityUnit
from app.templates import templates
from app.utils import calculate_price_per_100

router = APIRouter(prefix="/products", tags=["products"])


def _get_filter_options(session) -> tuple[list[str], list[str]]:
    # SQLModel annotiert Felder als Python-Typen; zur Laufzeit sind es
    # SQLAlchemy-Column-Ausdrücke — bekannte Limitation, daher type: ignore.
    categories = sorted(
        session.exec(
            select(Product.category).where(Product.category.is_not(None)).distinct()  # type: ignore
        ).all()
    )
    stores = sorted(
        session.exec(
            select(Product.store).where(Product.store.is_not(None)).distinct()  # type: ignore
        ).all()
    )
    return categories, stores


@router.get("/", response_class=HTMLResponse)
def list_products(
    request: Request,
    session: SessionDep,
    category: Annotated[Optional[str], Query()] = None,
    certification: Annotated[Optional[str], Query()] = None,
    store: Annotated[Optional[str], Query()] = None,
    group_id: Annotated[Optional[int], Query()] = None,
    q: Annotated[Optional[str], Query()] = None,
    deleted: Annotated[Optional[int], Query()] = None,
):
    stmt = select(Product)
    if category:
        stmt = stmt.where(Product.category == category)
    if certification:
        stmt = stmt.where(Product.certification == certification)
    if store:
        stmt = stmt.where(Product.store == store)
    if group_id:
        stmt = stmt.where(Product.group_id == group_id)
    if q:
        stmt = stmt.where(Product.name.contains(q))  # type: ignore

    products = session.exec(stmt.order_by(Product.created_at.desc())).all()  # type: ignore
    groups = session.exec(select(ProductGroup).order_by(ProductGroup.name)).all()
    categories, stores = _get_filter_options(session)

    flash = "Artikel wurde gelöscht." if deleted else None

    return templates.TemplateResponse(
        request,
        "products/list.html",
        {
            "products": products,
            "groups": groups,
            "categories": categories,
            "stores": stores,
            "certifications": Certification,
            "flash": flash,
            "filters": {
                "category": category,
                "certification": certification,
                "store": store,
                "group_id": group_id,
                "q": q,
            },
        },
    )


@router.get("/new", response_class=HTMLResponse)
def new_product_form(request: Request, session: SessionDep):
    groups = session.exec(select(ProductGroup).order_by(ProductGroup.name)).all()
    categories, stores = _get_filter_options(session)
    return templates.TemplateResponse(
        request,
        "products/form.html",
        {
            "product": None,
            "groups": groups,
            "categories": categories,
            "stores": stores,
            "certifications": Certification,
            "units": QuantityUnit,
        },
    )


@router.post("/", response_class=RedirectResponse)
def create_product(
    session: SessionDep,
    name: Annotated[str, Form()],
    quantity_amount: Annotated[float, Form()],
    quantity_unit: Annotated[QuantityUnit, Form()],
    price: Annotated[float, Form()],
    certification: Annotated[Certification, Form()],
    brand: Annotated[Optional[str], Form()] = None,
    category: Annotated[Optional[str], Form()] = None,
    store: Annotated[Optional[str], Form()] = None,
    purchase_date: Annotated[Optional[str], Form()] = None,
    notes: Annotated[Optional[str], Form()] = None,
    group_id: Annotated[Optional[int], Form()] = None,
):
    try:
        parsed_date = date.fromisoformat(purchase_date) if purchase_date else None
    except ValueError:
        raise HTTPException(
            status_code=422, detail="Ungültiges Datumsformat. Erwartet: YYYY-MM-DD"
        )

    price_per_100 = calculate_price_per_100(price, quantity_amount, quantity_unit)

    product = Product(
        name=name,
        brand=brand or None,
        category=category or None,
        certification=certification,
        quantity_amount=quantity_amount,
        quantity_unit=quantity_unit,
        store=store or None,
        price=price,
        price_per_100=price_per_100,
        purchase_date=parsed_date,
        notes=notes or None,
        group_id=group_id or None,
    )
    session.add(product)
    session.commit()
    session.refresh(product)
    return RedirectResponse(f"/products/{product.id}?created=1", status_code=303)


@router.get("/{product_id}", response_class=HTMLResponse)
def product_detail(
    request: Request,
    session: SessionDep,
    product_id: int,
    created: Annotated[Optional[int], Query()] = None,
    updated: Annotated[Optional[int], Query()] = None,
):
    product = session.get(Product, product_id)
    if not product:
        return RedirectResponse("/products", status_code=303)

    group_products = []
    if product.group_id:
        group_products = session.exec(
            select(Product)
            .where(Product.group_id == product.group_id)
            .order_by(Product.price_per_100)  # type: ignore
        ).all()

    flash = None
    if created:
        flash = "Artikel wurde erfolgreich erstellt."
    elif updated:
        flash = "Artikel wurde erfolgreich aktualisiert."

    min_ppu = min(
        (p.price_per_100 for p in group_products if p.price_per_100 is not None),
        default=None,
    )

    return templates.TemplateResponse(
        request,
        "products/detail.html",
        {
            "product": product,
            "group_products": group_products,
            "flash": flash,
            "min_ppu": min_ppu,
        },
    )


@router.get("/{product_id}/edit", response_class=HTMLResponse)
def edit_product_form(request: Request, session: SessionDep, product_id: int):
    product = session.get(Product, product_id)
    if not product:
        return RedirectResponse("/products", status_code=303)

    groups = session.exec(select(ProductGroup).order_by(ProductGroup.name)).all()
    categories, stores = _get_filter_options(session)

    return templates.TemplateResponse(
        request,
        "products/form.html",
        {
            "product": product,
            "groups": groups,
            "categories": categories,
            "stores": stores,
            "certifications": Certification,
            "units": QuantityUnit,
        },
    )


@router.post("/{product_id}/edit", response_class=RedirectResponse)
def update_product(
    session: SessionDep,
    product_id: int,
    name: Annotated[str, Form()],
    quantity_amount: Annotated[float, Form()],
    quantity_unit: Annotated[QuantityUnit, Form()],
    price: Annotated[float, Form()],
    certification: Annotated[Certification, Form()],
    brand: Annotated[Optional[str], Form()] = None,
    category: Annotated[Optional[str], Form()] = None,
    store: Annotated[Optional[str], Form()] = None,
    purchase_date: Annotated[Optional[str], Form()] = None,
    notes: Annotated[Optional[str], Form()] = None,
    group_id: Annotated[Optional[int], Form()] = None,
):
    product = session.get(Product, product_id)
    if not product:
        return RedirectResponse("/products", status_code=303)

    try:
        parsed_date = date.fromisoformat(purchase_date) if purchase_date else None
    except ValueError:
        raise HTTPException(
            status_code=422, detail="Ungültiges Datumsformat. Erwartet: YYYY-MM-DD"
        )

    product.name = name
    product.brand = brand or None
    product.category = category or None
    product.certification = certification
    product.quantity_amount = quantity_amount
    product.quantity_unit = quantity_unit
    product.store = store or None
    product.price = price
    product.price_per_100 = calculate_price_per_100(
        price, quantity_amount, quantity_unit
    )
    product.purchase_date = parsed_date
    product.notes = notes or None
    product.group_id = group_id or None

    session.add(product)
    session.commit()
    return RedirectResponse(f"/products/{product_id}?updated=1", status_code=303)


@router.post("/{product_id}/delete", response_class=RedirectResponse)
def delete_product(session: SessionDep, product_id: int):
    product = session.get(Product, product_id)
    if product:
        session.delete(product)
        session.commit()
    return RedirectResponse("/products?deleted=1", status_code=303)
