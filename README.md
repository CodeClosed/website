# 🖋️ Vihaan Varshney — Editorial Engineering Portfolio

[![Live Site](https://img.shields.io/badge/Live-Portfolio-2563eb?style=flat-square&logo=google-chrome&logoColor=white)](https://vihaanvarshney.com/)
[![GitHub](https://img.shields.io/badge/GitHub-CodeClosed-18181b?style=flat-square&logo=github&logoColor=white)](https://github.com/CodeClosed)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Vihaan_Varshney-0a66c2?style=flat-square&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/vihaan-varshney/)
[![License: MIT](https://img.shields.io/badge/License-MIT-15803d?style=flat-square)](LICENSE)

An architectural, editorial engineering portfolio for **Vihaan Varshney**, Software & AI/ML Engineer and B.Tech CSE (AI & ML) student at VIT Vellore. Built with pure **HTML5, CSS3, and modern Vanilla JavaScript** with a precision-hairline, typography-first design system.

---

## ✨ Key Highlights & Features

### 1. 📖 Architectural Editorial Aesthetic
- **Warm Paper Canvas**: Light theme (`#fafaf9`) paired with crisp white surfaces (`#ffffff`), zinc ink typography (`#18181b`), and subtle 1px hairline borders (`rgba(24, 24, 27, 0.08)`).
- **Literary & Technical Typography**: Headings set in *Newsreader*, body copy in *Inter*, and technical tags in *JetBrains Mono*.
- **Royal Blue Accent System**: Restrained academic blue accents (`#2563eb` / `#1d4ed8`) across editorial highlights, active states, and interactive controls.
- **WCAG AA Light & Dark Mode**: System-aware theme switcher with seamless transition and `localStorage` persistence.

### 2. 💼 Industry Experience & Leadership
- **AI / ML Intern @ Carbonetics Carbon Capture Pvt. Ltd.** (Summer 2026 • Remote / New Delhi): End-to-end applied ML pipelines for industrial carbon capture, EDA, preprocessing, feature engineering, regression/classification modeling, and FastAPI model serving.
- **Google Student Ambassador**: Leadership & community outreach.
- **Interactive Collapsible Accordions**: Semantic `<details>` / `<summary>` cards with rotating `Details ↓` indicators and direct links to repositories and credentials.

### 3. 🎛️ Interactive Domain Filters (Zero-Reload)
- **Technical Stack & Skills**: Filter across core engineering, AI/ML, web, databases, and systems categories.
- **Featured Projects (9 Systems)**: Filter across *Compilers & Systems*, *AI & Deep Learning*, *Full-Stack & Databases*, and *Front-End & Browser Extensions*.
- **Education Journey**: Filter between *Undergraduate (VIT Vellore)* and *High School (CBSE 12th)*.

### 4. 🛠️ Featured Engineering Projects (9)
1. **[The Fresh Programming Language](https://github.com/CodeClosed/fresh-lang)** — Statically-typed language with Pratt parser, bytecode compiler, stack VM, mark-and-sweep GC, and published PyPI release.
2. **[OS Process Simulator & CPU Scheduler](https://github.com/CodeClosed/OS-Project-PCB-State)** — 5-state PCB lifecycle visualizer with 6 CPU scheduling algorithms and dynamic Gantt charts.
3. **[NutriMenu AI Platform](https://github.com/CodeClosed/AI-Project)** — Biometric 3-tier food recommendation system with EasyOCR text extraction and Google Gemini Flash.
4. **[Chest X-Ray AI Analysis System](https://github.com/CodeClosed/Cloud-Project)** — Dual-model medical imaging service (U-Net lung segmentation + EfficientNetB0 classification) with Grad-CAM heatmaps.
5. **[FIX_MASTER Service Dispatch](https://github.com/CodeClosed/FIX_MASTER)** — Relational PostgreSQL system with 3NF/BCNF schema normalization, automated audit triggers, and stored procedures.
6. **[FixPlz Facilities & Work-Orders](https://github.com/sudeep-codes/FixPlz)** — Collaborative campus grievance platform with PostgreSQL Row-Level Security (RLS) and Celery task queues.
7. **[Web-Based Inventory Management](https://github.com/CodeClosed/Web-Programing-Project-IMS-24BAI0158)** — Client-side inventory platform with CSV/JSON import/export and audit logs.
8. **[Minimalist Editorial Portfolio (Website 2.0)](https://github.com/CodeClosed/website)** — Typography-first personal engineering portfolio with zero-reload domain filters, collapsible experience accordions, and system-aware light/dark theming.
9. **[New Tab Dashboard (Brave & Chrome Extension)](https://github.com/CodeClosed/brave-newtab-dashboard)** — Local-first Manifest V3 New Tab extension featuring a two-stage glass architecture, collections hub, tabbed stack view, free-drag widgets, floating dock, Spaces, and automated snapshots.

### 5. 📜 Verified Credentials & Downloadable Resume
- **Downloadable ATS Resume**: Direct download link to [`Resume.pdf`](Resume.pdf).
- **Verified Credentials**: AWS Academy Graduate Credly badges, IIIT Delhi / NPTEL Human Computer Interaction, Udemy Machine Learning A-Z, and HarvardX CS50P.

---

## 📂 Repository Structure

```text
├── index.html              # Main semantic HTML5 document
├── styles.css              # Editorial styling, typography & light/dark theme tokens
├── script.js               # Theme toggler, filters, mobile drawer & clipboard actions
├── chat-widget.css         # Floating Vihaan AI chat widget styles (theme-token synced)
├── chat-widget.js          # Vanilla JS chat widget (session history, sources, retry)
├── backend/                # CPU-only FastAPI + ChromaDB + Gemini RAG backend
│   ├── app/                # FastAPI endpoints, hybrid retriever, Gemini generator
│   ├── data/               # Structured JSON knowledge base
│   ├── tests/              # Pytest suite (retrieval, API, rate limit, anti-hallucination)
│   ├── Dockerfile          # Container image for Render / Railway / Cloud Run
│   └── README.md           # Backend setup & deployment guide
├── Resume.pdf              # Crisp 1-page ATS-friendly resume
├── og-image.png            # 1200x630 Open Graph social preview card
├── robots.txt              # Search engine crawler directives
├── sitemap.xml             # XML sitemap for vihaanvarshney.com
├── CNAME                   # Custom domain configuration
├── LICENSE                 # MIT License
├── README.md               # Project documentation & overview
└── favicon/                # Comprehensive favicon suite & web manifest
    ├── favicon.svg         # High-DPI scalable vector SVG favicon
    ├── favicon.ico         # Multi-size 16x16 & 32x32 raster ICO
    ├── favicon-16x16.png   # 16px PNG favicon
    ├── favicon-32x32.png   # 32px PNG favicon
    ├── apple-touch-icon.png# 180px iOS touch icon
    └── site.webmanifest    # Web app manifest
```

---

## 🚀 Running Locally

No package manager, build step, or runtime dependencies are required:

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/CodeClosed/website.git
   cd website
   ```

2. **Open in Browser**:
   - Double-click `index.html` to open directly in any browser.
   - Or start a local lightweight web server:
     ```bash
     python -m http.server 8000
     ```
     Then navigate to `http://localhost:8000`.

---

## 🤖 Vihaan AI — RAG Portfolio Assistant

An editorial floating AI chat widget integrated into the portfolio, backed by a modular CPU-only Python RAG service in [`backend/`](backend/README.md):

- **Frontend Widget (`chat-widget.css`, `chat-widget.js`)**: Bottom-right floating widget using the portfolio's light/dark CSS tokens, session history, suggested questions, clickable source chips, and retry handling.
- **RAG Backend (`backend/`)**: FastAPI + `all-MiniLM-L6-v2` (CPU) + ChromaDB + hybrid retrieval (structured, semantic, metadata-filtered, URL) + Google Gemini API.
- **Local Full-Stack Run**:
  1. Start the backend: `cd backend && .venv\Scripts\uvicorn app.main:app --reload --port 8000`
  2. Serve the static frontend from root: `python -m http.server 8080`
  3. Open `http://localhost:8080` — the widget automatically targets `http://127.0.0.1:8000` locally.

---

## 📬 Contact & Connect

- **Portfolio**: [vihaanvarshney.com](https://vihaanvarshney.com/)
- **Email**: [vihaan.varshney@outlook.com](mailto:vihaan.varshney@outlook.com)
- **LinkedIn**: [linkedin.com/in/vihaan-varshney](https://www.linkedin.com/in/vihaan-varshney/)
- **GitHub**: [github.com/CodeClosed](https://github.com/CodeClosed)

---

*Designed and engineered by Vihaan Varshney. Licensed under the [MIT License](LICENSE).*
