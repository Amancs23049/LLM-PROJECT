# LLM-Powered Flashcard Generator

This project is a Streamlit app that turns study material into flashcards using a local Hugging Face language model.

You can:
- upload `.pdf`, `.txt`, or `.docx` files
- paste notes directly into the app
- extract text from a URL
- generate flashcards automatically
- study, quiz yourself, and review analytics
- export decks as JSON, CSV, PDF, or Anki packages

## Tech Stack

- Python
- Streamlit
- Hugging Face Transformers
- PyTorch
- PyPDF2
- python-docx
- Plotly

## Project Structure

```text
LLM_flashcard_generator-main/
  LLM_flashcard_generator-main/
    app.py
    requirements.txt
    readme.md
    utils/
    flashcard_decks/
```

Important: the runnable app files are inside the inner `LLM_flashcard_generator-main` folder.

## How to Run

### 1. Open the project folder

From PowerShell:

```powershell
cd "C:\Users\pande\OneDrive\Desktop\LLM_flashcard_generator-main\LLM_flashcard_generator-main"
```

### 2. Create a virtual environment

```powershell
py -m venv venv
```

### 3. Activate the virtual environment

```powershell
.\venv\Scripts\activate
```

### 4. Install dependencies

```powershell
py -m pip install -r requirements.txt
```

### 5. Start the app

```powershell
py -m streamlit run app.py
```

After that, open the local URL shown in the terminal, usually:

```text
http://localhost:8501
```

## First Run Notes

- The app downloads the Hugging Face model `google/flan-t5-base` the first time you generate flashcards.
- Because of that, the first generation may take longer than later runs.
- Internet access is required for the first model download.

## Supported Inputs

- PDF files
- TXT files
- DOCX files
- Raw pasted text
- Web page URLs

## Main Features

- Generate flashcards from learning material
- Save decks locally
- Review cards in study mode
- Take quizzes generated from saved cards
- Track deck analytics
- Export decks for reuse

## Troubleshooting

### `requirements.txt` not found

You are probably running commands from the outer folder instead of the inner app folder.

Use:

```powershell
cd "C:\Users\pande\OneDrive\Desktop\LLM_flashcard_generator-main\LLM_flashcard_generator-main"
```

### `streamlit` is not recognized

Use:

```powershell
py -m streamlit run app.py
```

### Model download is slow

That is normal on the first run because `google/flan-t5-base` must be downloaded and cached locally.

## Screenshots

Sample screenshots are included in the repository for UI preview.

## Future Improvements

- Add better duplicate-question filtering
- Support more export formats and customization
- Improve generation quality for longer source text
- Add deployment instructions for Streamlit Cloud or Hugging Face Spaces
