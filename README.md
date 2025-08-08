# SARATHI-AI Hackathon Submission

This project is a FastAPI backend that answers questions about a given policy document.

## How to Run

1.  **Clone the repository:**
    ```
    git clone [https://github.com/ashutosh-012/SARATHI-AI.git](https://github.com/ashutosh-012/SARATHI-AI.git)
    cd SARATHI-AI
    ```

2.  **Set up the environment:**
    ```
    python -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    ```

3.  **Create a `.env` file** and add your Google API key:
    ```
    GOOGLE_API_KEY="YOUR_API_KEY"
    ```

4.  **Run the server:**
    ```
    uvicorn main:app --host 0.0.0.0 --port 8000
    ```

5.  The API will be available at `http://localhost:8000`.