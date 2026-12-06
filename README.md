# Travel Assistant

* **Demo**: [https://travel-assistant-gigp.onrender.com/](https://travel-assistant-gigp.onrender.com/)
* **Introducation**: [Travel Assistant](https://buymeacoffee.com/qingning618/travel-to-do-assistant)

A single-page Gradio web application for multi-segment trip planning, AI-assisted day-by-day trip plan generation, and travel to-do list management.

---

## Features

- **Multi-Segment Trip Builder (`Travel Information`)**:
  - Add, delete the last segment, or clear all segments with required destination and start/end dates.
  - Enforces chronological date order (`End Date` later than `Start Date`) and requires subsequent segments' `Start Date` to match the previous segment's `End Date`.
  - Displays a compact text list of trip segments alongside a summary in the left column.
- **Customizable Day-by-Day Trip Plan (`Custom Trip Plan`)**:
  - Supports three detail levels:
    - **Detailed**: 3 slots per day (`Morning` / `Afternoon` / `Evening` or `上午` / `下午` / `晚上`).
    - **Balanced**: 2 slots per day (`Daytime` / `Night` or `白天` / `夜晚`).
    - **Overview**: 1 slot per day (`All Day` or `全天`).
  - Automatically adapts generated descriptions, time slots, and to-do items to Simplified Chinese when Chinese characters are detected in destinations, or English otherwise.
  - Uses an **Editable Preview -> Apply to Table** workflow before rendering a full-width schedule table (`Day | Date | Destination | Time Slot | Activity & Notes`).
- **Context-Aware Travel To-Do Items (`Travel To-Do Items`)**:
  - Generates supplementary pre-trip and on-trip to-dos based on trip segments, generated trip plan items, and existing to-dos while avoiding duplicates.
  - Supports editing preview lines before applying to the interactive to-do table, toggling completion checkboxes, and clearing completed or all items.

---

## Project Structure

```text
.
├── app.py           # Single-page Gradio UI and event bindings
├── config.py        # Model configuration, API client setup, and server port
├── trip_service.py  # Trip segment validation, state updates, summary, and compact list formatting
├── plan_service.py  # Trip plan preview parsing, table formatting, summary, and clearing
├── todo_service.py  # To-do preview parsing, completion sync, progress summary, and cleanup
└── ai_service.py    # LLM prompts, granularity & language rules, and trip/to-do preview generation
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