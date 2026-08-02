# ⚡ Textual Pokédex

> **A modern, terminal-native Pokédex built with Python and Textual.**
> Fast, beautiful and interactive — bringing the classic Pokédex experience to the terminal with a polished UI, smooth navigation and clean architecture.

---

<p align="center">

![Python](https://img.shields.io/badge/Python-3.13+-3776AB?style=for-the-badge\&logo=python\&logoColor=white)
![Textual](https://img.shields.io/badge/Textual-Terminal_UI-5E5CE6?style=for-the-badge)
![Ruff](https://img.shields.io/badge/Linted_with-Ruff-D7FF64?style=for-the-badge)
![Mypy](https://img.shields.io/badge/Type_Checked-Mypy-blue?style=for-the-badge)
![Pytest](https://img.shields.io/badge/Tested_with-pytest-0A9EDC?style=for-the-badge)

</p>

---

## ✨ Overview

Textual Pokédex is a fully interactive terminal application inspired by the iconic Pokédex.

Instead of being just another API wrapper, the project focuses on creating a **desktop-like user experience inside the terminal**, combining modern Python development practices with responsive UI components, smooth navigation, sprite rendering and clean software architecture.

The application consumes data from **PokéAPI** and presents it through an elegant interface built entirely with **Textual**.

---



## 🚀 Features

* 🎮 Beautiful Pokédex-inspired terminal interface
* 🔍 Browse Pokémon with smooth navigation
* ❤️ Save and manage favorite Pokémon
* ⚖️ Compare two Pokémon side-by-side
* 📊 Interactive stat visualization
* 🖼️ Sprite rendering directly inside the terminal
* 🌐 Live data powered by PokéAPI
* ⚡ Responsive keyboard-driven workflow
* 🎨 Custom Textual styling
* 🧩 Modular, maintainable architecture

---

## 🏗️ Architecture

The project is organized into small, focused modules following clean separation of responsibilities.

```text
pokedex/
│
├── app.py          # Main Textual application
├── service.py      # PokéAPI communication
├── theme.py        # UI helpers and styling
│
assets/
├── styles/
│   └── pokedex.tcss
│
legacy/             # Legacy reference code
tests/              # Test suite
main.py             # Entry point
```

---

## 🛠 Tech Stack

| Technology   | Purpose                   |
| ------------ | ------------------------- |
| Python 3.13+ | Core language             |
| Textual      | Terminal UI framework     |
| PokéAPI      | Pokémon data source       |
| httpx        | HTTP client               |
| Pillow       | Image processing          |
| rich-pixels  | Terminal sprite rendering |
| pytest       | Testing                   |
| Ruff         | Linting                   |
| mypy         | Static type checking      |
| pre-commit   | Git hooks                 |

---

## ⚡ Getting Started

### Clone the repository

```bash
git clone https://github.com/yourusername/textual-pokedex.git

cd textual-pokedex
```

---

### Option A: Using `uv` (recommended)

[uv](https://github.com/astral-sh/uv) is a fast Python package and project manager that handles the virtual environment and dependency installation for you.

**Install uv** (if you don't have it yet)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Windows (PowerShell)**

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**Sync dependencies and create the environment**

```bash
uv sync
or
uv sync --extra dev (for development)
```

**Launch the application**

```bash
uv run main.py
```

That's it — `uv sync` creates the `.venv` automatically and installs all dependencies.

---

### Option B: Using `venv` + `pip`

### Create a virtual environment

```bash
python -m venv .venv
```

### Activate it

**Linux / macOS**

```bash
source .venv/bin/activate
```

**Windows**

```powershell
.venv\Scripts\activate
```

### Install dependencies

```bash
pip install -e ".[dev]"
```

### Launch the application

```bash
python main.py
```

---

## ✅ Development

Run the complete quality checks:

```bash
pytest -q

ruff check .

mypy pokedex
```

---

## 🔄 Continuous Integration

GitHub Actions automatically runs:

* ✅ Tests
* ✅ Ruff
* ✅ Mypy

for every push and pull request, ensuring the project remains stable and production-ready.

---

## 🎯 Project Goals

This project demonstrates:

* modern Python development
* terminal UI design with Textual
* clean architecture
* API integration
* type-safe code
* testing practices
* maintainable project structure
* developer tooling and CI/CD

---

## 🙌 Acknowledgements

* **Textual** for making modern terminal interfaces possible.
* **PokéAPI** for providing free Pokémon data.

---

## 📄 License

This project is released under the MIT License.
