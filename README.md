# CommLearn — Interactive Communication Simulator

An interactive full-stack laboratory for visualizing **Modulation**, **Channel Effects (Pulse Shaping / Eye Diagrams / BER)**, and **Step-by-Step Demodulation**, with an isolated **Admin Script Studio** that strictly gates what students see through an explicit **Publish** workflow.

## Project Structure

```text
├── backend/
│   ├── main.py                      # FastAPI app entrypoint & CORS/router setup
│   ├── requirements.txt             # Python dependencies (fastapi, uvicorn, numpy, pydantic)
│   ├── published_registry.json      # Explicit manifest of scripts published to students
│   ├── core/                        # Shared backend infrastructure
│   │   ├── paths.py                 # Directory resolution & filename/name validation
│   │   ├── registry.py              # Draft vs. Published state management
│   │   └── runner.py                # Isolated subprocess script executor & JSON sanitizer
│   ├── routers/                     # HTTP API endpoints
│   │   ├── signals.py               # Student modulation endpoints (published only)
│   │   ├── demodulation.py          # Student demodulation endpoints (published only)
│   │   └── admin.py                 # Admin studio endpoints (draft, test, publish, unpublish, delete)
│   ├── simulations/                 # Modulation plugin scripts (.py)
│   ├── demodulations/               # Step-by-step demodulation scripts (.py) + _dsp_utils.py
│   └── templates/                   # Starter script templates for Admin Code Editor
│       ├── modulation_template.py
│       └── demodulation_template.py
│
├── frontend/
│   ├── package.json
│   └── src/
│       ├── api/client.js            # Centralized API client (VITE_API_URL or localhost:8000)
│       ├── components/Navbar.*      # Top navigation, theme toggle, Student/Admin switch
│       ├── pages/
│       │   ├── Home.*               # Module launchpad
│       │   ├── SignalVisualizer.*   # Modulation, Constellation, Eye Diagram & BER plots
│       │   ├── Demodulator.*        # Animated 5-stage step-by-step receiver lab
│       │   └── AdminPanel.*         # Script Studio (Test, Save Draft, Publish, Unpublish, Delete)
│       ├── App.jsx                  # Route configuration
│       └── index.css                # Unified design tokens, layout shell & theme variables
│
├── prompts/                         # Copy-paste LLM prompts to generate new mod/demod scripts
└── example_simulations/             # Reference standalone simulation scripts
```

## How Publishing Works (Draft vs. Published)

- Placing or saving a `.py` file into `backend/simulations/` or `backend/demodulations/` stores it as an **Unpublished Draft**. It will **not** appear in the student **Visualizer** or **Demodulator** UI.
- Only scripts explicitly recorded in `backend/published_registry.json` (via the **Publish** button in **Admin Panel**) are exposed on student endpoints.
- Admins can **Save Draft**, **Test Script**, **Publish**, **Unpublish** (hide from students while keeping the file), **Edit**, or **Delete** scripts at any time.

## Running Locally

**Backend:**
```powershell
cd backend
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

**Frontend:**
```powershell
npm --prefix frontend run dev
```
