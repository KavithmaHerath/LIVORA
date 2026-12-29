## LIVORA – Modern Home & Lifestyle E-commerce Platform

<p align="center">
  <img src="static/images/livora-home.jpg" alt="LIVORA" width="100%">
</p>

<p align="center">
  <strong>Thoughtful pieces for a more beautiful everyday.</strong>
  <br>
  <br>
  A refined home and lifestyle shopping experience, bringing thoughtfully curated products, effortless browsing, and convenient online shopping together in one modern e-commerce platform.
</p>

---

## 🏡 Overview

**LIVORA** is a Django-powered e-commerce platform for a home and living retail business. It brings product discovery, customer accounts, shopping, order placement and day-to-day store operations together in one web application.

Customers can explore a structured product catalogue, view product information, save items to a wishlist, manage a shopping cart, place orders and follow their order history. Behind the storefront, role-based workspaces give administrators and managers tools to oversee products, stock, orders, customers and website content.

The application is designed around the operational needs of an online retail store—not just a product listing page—with configurable store settings, order records, customer reviews, activity history and operational notifications.


## ✨ Key Features

- 🛍️ **Online Shopping Experience** — Product discovery, category browsing, product details and search.
- 🧺 **Cart & Wishlist** — Shopping cart management, quantity updates and saved favourites.
- 📦 **Order & Fulfilment** — Checkout, order placement, delivery management, order tracking and order history.
- 💳 **Payments & Invoicing** — Cash on Delivery, Card payment, payment tracking, refunds and PDF invoices.
- 👤 **Customer Experience** — Account management, customer dashboard, product reviews and enquiries.
- 🏬 **Store Management** — Centralised product catalogue, inventory, category, customer and order management.
- 🔐 **Staff & Access Management** — Administrator and manager dashboards with role-based permissions.
- 📊 **Business Administration** — Sales reports, operational notifications, activity tracking and store configuration.
- 🌐 **Storefront Management** — Homepage content, promotional banners, delivery fees, tax and payment settings.
- ✉️ **Customer Communication** — Contact enquiries, newsletter subscriptions and email notifications.


## 🧱 Technology Stack

| Category | Technologies |
|---|---|
| **Frontend** | HTML5, CSS3, JavaScript |
| **Backend** | Python, Django |
| **Database** | MySQL |
| **Data Visualization** | Chart.js |
| **Authentication** | Django Authentication with Custom User Model |
| **Image Processing** | Pillow |
| **PDF Generation** | ReportLab |
| **Development Tools** | Git, GitHub |


## 🏛️ Application Design

LIVORA uses a modular Django project structure. Each business area is maintained as a dedicated Django application, while the shared project configuration coordinates URL routing, settings, authentication and database access.

```text
Browser
   │
   ▼
Django URL Configuration
   │
   ├── Public storefront
   ├── Accounts & role-based access
   ├── Products & categories
   ├── Cart, wishlist & checkout
   ├── Orders & reviews
   ├── Contact & newsletter
   └── Management dashboards
           │
           ▼
     Django application logic
           │
           ├── Models and business data
           ├── Forms and validation
           ├── Role / permission checks
           └── Templates and static assets
           │
           ▼
         MySQL
```

## 📁 Project Structure

```text
Livora/
├── apps/
│   ├── accounts/       # Custom users, authentication, password reset and dashboards
│   ├── cart/           # Customer shopping cart
│   ├── categories/     # Product category hierarchy
│   ├── contact/        # Customer contact enquiries
│   ├── dashboard/      # Admin/manager operations, permissions, reports and settings
│   ├── orders/         # Checkout, order records and invoices
│   ├── products/       # Product catalogue and product management
│   ├── reviews/        # Customer product reviews
│   ├── website/        # Homepage, banners, content and newsletter
│   └── wishlist/       # Saved customer products
│
├── config/             # Django settings, root URLs, ASGI and WSGI
├── media/              # Uploaded product, category and website images
├── static/
│   ├── css/            # Storefront and dashboard stylesheets
│   ├── images/         # Brand and interface images
│   └── js/             # Frontend JavaScript
├── templates/          # Django HTML templates
├── .env.example        # Environment variable template
├── manage.py
├── requirements.txt
└── README.md
```

## ⚙️ Installation & Setup

**1. Clone the repository**
```bash
git clone <repository-url>
cd Livora
```

**2. Create a virtual environment and install dependencies**
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**3. Configure the environment**

Create a `.env` file in the project root and configure the required Django and MySQL settings.

**4. Initialize the database**
```bash
python manage.py migrate
python manage.py createsuperuser
```

**5. Start the application**
```bash
python manage.py runserver

```

## 🔐 Access & Roles

The project uses a custom user model with email-based authentication and three application roles:

| Role | Intended access |
|---|---|
| **Customer** | Storefront, personal account, cart, wishlist, checkout, order history and product reviews |
| **Manager** | Assigned operational areas according to configured manager permissions |
| **Administrator** | Full administrative workspace and staff, store and operational management |

Manager permissions are configurable and cover individual operational capabilities. Access should always be assigned according to the responsibilities of each staff member.


## 🎯 Project Objectives

- 🛍️ **Enhance Online Shopping** – Deliver a seamless and intuitive e-commerce experience for discovering and purchasing home and lifestyle products.
- 🏡 **Centralize Retail Operations** – Bring product, inventory, customer and order management into one integrated platform.
- 📦 **Optimize Order Fulfilment** – Streamline order processing, payment tracking and delivery management.
- 👥 **Strengthen Customer Experience** – Improve customer engagement through personalized accounts, wishlists, product reviews and order tracking.
- 🔐 **Ensure Operational Control** – Implement role-based access and permissions for secure and efficient store administration.
- 📊 **Support Business Growth** – Provide centralized business insights and a scalable foundation for future retail expansion.


## 🔮 Future Improvements

- 💳 **Secure Payment Gateway Integration** – Integrate trusted payment providers to support real-time online payments, automated payment verification, refunds and transaction reconciliation.

- 🚚 **End-to-End Order Fulfilment** – Introduce delivery partner integration, shipment tracking, automated fulfilment updates and improved delivery coordination.

- 🤝 **Supplier & Product Sourcing Management** – Introduce supplier records, procurement tracking, purchase history and supplier performance monitoring to strengthen stock management operations.

- 📱 **Mobile Commerce Experience** – Develop a Progressive Web Application (PWA) to provide an installable, mobile-friendly shopping experience with improved accessibility.


## 👩‍💻 Author

**Kavithma Herath**

**LIVORA – Modern Home & Lifestyle E-commerce Platform** 

---

<p align="center">
  <strong>LIVORA</strong><br>
<em>Elevate Your Space. Inspire Your Life.</em>
</p>
