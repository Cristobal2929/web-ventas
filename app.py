# -*- coding: utf-8 -*-
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, RedirectResponse
import os
from sqlalchemy import Column, Integer, String, Float, create_engine, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

app = FastAPI()

# ---------- Database setup ----------
DATABASE_URL = "sqlite:///sales.db"
engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Sale(Base):
    __tablename__ = "sales"

    id = Column(Integer, primary_key=True, index=True)
    product_name = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)


Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- Routes ----------
@app.get("/", response_class=HTMLResponse)
def read_root():
    db = next(get_db())
    sales = db.query(Sale).order_by(Sale.id.desc()).all()
    total = db.query(func.sum(Sale.quantity * Sale.price)).scalar() or 0.0

    rows_html = ""
    for s in sales:
        subtotal = s.quantity * s.price
        rows_html += f"""
        <tr>
            <td>{s.id}</td>
            <td>{s.product_name}</td>
            <td>{s.quantity}</td>
            <td>${s.price:.2f}</td>
            <td>${subtotal:.2f}</td>
        </tr>
        """

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Web de Ventas</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {{font-family: Arial, sans-serif; margin: 20px;}}
            h1 {{text-align: center;}}
            form {{max-width: 500px; margin: auto;}}
            input, button {{width: 100%; padding: 8px; margin: 5px 0;}}
            table {{width: 100%; border-collapse: collapse; margin-top: 20px;}}
            th, td {{border: 1px solid #ddd; padding: 8px; text-align: center;}}
            th {{background-color: #f2f2f2;}}
            @media (max-width: 600px) {{
                table, thead, tbody, th, td, tr {{display: block;}}
                th {{position: absolute; left: -9999px; top: -9999px;}}
                td {{border: none; position: relative; padding-left: 50%;}}
                td:before {{
                    position: absolute;
                    left: 10px;
                    width: 45%;
                    white-space: nowrap;
                }}
                td:nth-of-type(1):before {{content: "ID";}}
                td:nth-of-type(2):before {{content: "Producto";}}
                td:nth-of-type(3):before {{content: "Cantidad";}}
                td:nth-of-type(4):before {{content: "Precio";}}
                td:nth-of-type(5):before {{content: "Subtotal";}}
            }}
        </style>
    </head>
    <body>
        <h1>Registro de Ventas</h1>
        <form action="/add" method="post">
            <input type="text" name="product_name" placeholder="Nombre del producto" required>
            <input type="number" name="quantity" placeholder="Cantidad" min="1" required>
            <input type="number" name="price" placeholder="Precio unitario" step="0.01" min="0" required>
            <button type="submit">Agregar Venta</button>
        </form>

        <h2>Ventas Registradas</h2>
        <table>
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Producto</th>
                    <th>Cantidad</th>
                    <th>Precio</th>
                    <th>Subtotal</th>
                </tr>
            </thead>
            <tbody>
                {rows_html if rows_html else '<tr><td colspan="5">No hay ventas registradas.</td></tr>'}
            </tbody>
        </table>

        <h2>Total Recaudado: ${total:.2f}</h2>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/add")
def add_sale(
    product_name: str = Form(...),
    quantity: int = Form(...),
    price: float = Form(...),
):
    db = next(get_db())
    new_sale = Sale(product_name=product_name, quantity=quantity, price=price)
    db.add(new_sale)
    db.commit()
    return RedirectResponse(url="/", status_code=303)


# ---------- Run ----------
if __name__ == "__main__":
    import os, uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))