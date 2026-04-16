from typing import Annotated, Optional

from fastapi import APIRouter, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import select

from app.database import SessionDep
from app.models import Product, ProductGroup
from app.templates import templates

router = APIRouter(prefix="/groups", tags=["groups"])


@router.get("/", response_class=HTMLResponse)
def list_groups(
    request: Request,
    session: SessionDep,
    deleted: Annotated[Optional[int], Query()] = None,
):
    groups = session.exec(select(ProductGroup).order_by(ProductGroup.name)).all()
    flash = "Vergleichsgruppe wurde gelöscht." if deleted else None
    return templates.TemplateResponse(
        request,
        "groups/list.html",
        {"groups": groups, "flash": flash},
    )


@router.get("/new", response_class=HTMLResponse)
def new_group_form(request: Request):
    return templates.TemplateResponse(
        request,
        "groups/form.html",
        {"group": None},
    )


@router.post("/", response_class=RedirectResponse)
def create_group(
    session: SessionDep,
    name: Annotated[str, Form()],
    description: Annotated[Optional[str], Form()] = None,
):
    group = ProductGroup(name=name, description=description or None)
    session.add(group)
    session.commit()
    session.refresh(group)
    return RedirectResponse(f"/groups/{group.id}?created=1", status_code=303)


@router.get("/{group_id}", response_class=HTMLResponse)
def group_detail(
    request: Request,
    session: SessionDep,
    group_id: int,
    created: Annotated[Optional[int], Query()] = None,
    updated: Annotated[Optional[int], Query()] = None,
):
    group = session.get(ProductGroup, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Vergleichsgruppe nicht gefunden")

    products = session.exec(
        select(Product)
        .where(Product.group_id == group_id)
        .order_by(Product.price_per_100)  # type: ignore
    ).all()

    available_products = session.exec(
        select(Product).where(Product.group_id.is_(None)).order_by(Product.name)  # type: ignore
    ).all()

    min_ppu = min(
        (p.price_per_100 for p in products if p.price_per_100 is not None),
        default=None,
    )
    max_ppu = max(
        (p.price_per_100 for p in products if p.price_per_100 is not None),
        default=None,
    )

    flash = None
    if created:
        flash = "Vergleichsgruppe wurde erstellt."
    elif updated:
        flash = "Vergleichsgruppe wurde aktualisiert."

    return templates.TemplateResponse(
        request,
        "groups/detail.html",
        {
            "group": group,
            "products": products,
            "available_products": available_products,
            "flash": flash,
            "min_ppu": min_ppu,
            "max_ppu": max_ppu,
        },
    )


@router.get("/{group_id}/edit", response_class=HTMLResponse)
def edit_group_form(request: Request, session: SessionDep, group_id: int):
    group = session.get(ProductGroup, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Vergleichsgruppe nicht gefunden")
    return templates.TemplateResponse(
        request,
        "groups/form.html",
        {"group": group},
    )


@router.post("/{group_id}/edit", response_class=RedirectResponse)
def update_group(
    session: SessionDep,
    group_id: int,
    name: Annotated[str, Form()],
    description: Annotated[Optional[str], Form()] = None,
):
    group = session.get(ProductGroup, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Vergleichsgruppe nicht gefunden")
    group.name = name
    group.description = description or None
    session.add(group)
    session.commit()
    return RedirectResponse(f"/groups/{group_id}?updated=1", status_code=303)


@router.post("/{group_id}/delete", response_class=RedirectResponse)
def delete_group(session: SessionDep, group_id: int):
    group = session.get(ProductGroup, group_id)
    if group:
        products = session.exec(
            select(Product).where(Product.group_id == group_id)
        ).all()
        for product in products:
            product.group_id = None
            session.add(product)
        session.delete(group)
        session.commit()
    return RedirectResponse("/groups?deleted=1", status_code=303)


@router.post("/{group_id}/add-product", response_class=RedirectResponse)
def add_product_to_group(
    session: SessionDep,
    group_id: int,
    product_id: Annotated[int, Form()],
):
    product = session.get(Product, product_id)
    if product:
        product.group_id = group_id
        session.add(product)
        session.commit()
    return RedirectResponse(f"/groups/{group_id}", status_code=303)


@router.post("/{group_id}/remove-product/{product_id}", response_class=RedirectResponse)
def remove_product_from_group(
    session: SessionDep,
    group_id: int,
    product_id: int,
):
    product = session.get(Product, product_id)
    if product and product.group_id == group_id:
        product.group_id = None
        session.add(product)
        session.commit()
    return RedirectResponse(f"/groups/{group_id}", status_code=303)
