# Travel Assistant

* **Demo**: [https://travel-assistant-gigp.onrender.com/](https://travel-assistant-gigp.onrender.com/)
* **Introducation**: [Travel Assistant](https://buymeacoffee.com/qingning618/travel-to-do-assistant)

A lightweight Gradio web app for planning multi-segment trips and managing travel to-dos with AI-assisted suggestions. Built with a clean teal theme, standard Gradio components, and a modular Python structure ready for local use or free cloud hosting on Render.

---

## Features

- **Multi-Segment Itinerary Entry**: Add consecutive trip legs with automatic carry-over of the previous segment's destination as the next origin and the previous end date as the next start date. Enforces `end_date > start_date`, calculates segment and total days, and supports deleting specific segments or clearing all segments.
- **To-Do Checklist & Progress Tracking**: Add tasks manually, edit or check off items directly in the table, track live completion progress, clear completed tasks, or clear all to-dos to start planning a new trip.
- **Preview Before Appending**: Generates supplementary to-dos from your trip segments and current checklist into an editable preview box so you can review, edit, or trim items before confirming deduplicated additions into the table.
- **Teal Theme & Render Ready**: Uses `gr.themes.Default(primary_hue="teal", secondary_hue="teal")` with default Gradio styling, binds to `0.0.0.0` and `PORT`, and works with OpenAI-compatible endpoints (such as Groq, OpenRouter, or Ollama).

---

## Project Structure

```text
.
├── app.py           # Gradio layout, state wiring, and server entrypoint
├── config.py        # Environment variables, PORT, and OpenAI client setup
├── trip_service.py  # Date parsing, validation, day calculation, and segment chaining
├── todo_service.py  # Checklist state, progress calculation, deduplication, and preview append
├── ai_service.py    # Prompt building, LLM calls, and structured response parsing
├── requirements.txt # Python dependencies
└── .gitignore       # Ignored cache, virtual environments, and local data files
```

---

## Quick Start (Local)

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Set environment variables for your OpenAI-compatible provider:

   ```bash
   export GROQ_API_KEY="your_api_key"
   export LLM_BASE_URL="https://api.groq.com/openai/v1"
   export LLM_MODEL_ID="openai/gpt-oss-120b"
   ```

   *(On Windows PowerShell, use `$env:GROQ_API_KEY="your_api_key"`.)*

3. Run the app:

   ```bash
   python app.py
   ```

---

### 🍋‍🟩 Support My Work

If you find my projects or tools helpful, feel free to buy me a coffee! Your support helps keep my open-source tools running and motivates me to build more.

[![Buy me a lime](https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20lime&emoji=🍋‍🟩&slug=qingning618&button_colour=40DCA5&font_colour=ffffff&font_family=Cookie&outline_colour=000000&coffee_colour=FFDD00)](https://buymeacoffee.com/qingning618)