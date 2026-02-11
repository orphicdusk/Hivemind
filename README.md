# HiveMind 

HiveMind is a next-generation Retail Operating System powered by Multi-Agent AI. It leverages autonomous agents to monitor inventory, forecast demand, and execute replenishment strategies in real-time.

## 🚀 Features

-   **Multi-Agent Architecture**: Autonomous agents for Monitoring, Forecasting, and Replenishment.
-   **Neural Forecasting**: Uses Prophet and LLMs (Gemini) to predict demand and explain decisions.
-   **Real-Time Dashboard**: Built with Streamlit, offering a "Pro" UI with dark mode and glassmorphism.
-   **Universal CSV Analysis**: Upload any inventory CSV to apply HiveMind's logic instantly.
-   **Explainable AI**: Every agent action is logged with reasoning, providing full transparency.

## 🛠️ Installation

1.  **Clone the Repository**
    ```bash
    git clone https://github.com/orphicdusk/HiveMind.git
    cd HiveMind
    ```

2.  **Set Up Virtual Environment**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Database Setup**
    Ensure you have MongoDB installed and running locally on port 27017.

5.  **Configuration**
    -   Copy `config.example.yaml` to `config.yaml` and update with your credentials.
        ```bash
        cp config.example.yaml config.yaml
        ```
    -   Create a `.env` file in the root directory and add your secrets:
        ```env
        MONGO_URI=mongodb://localhost:27017/hivemind
        GOOGLE_API_KEY=your_google_api_key_here
        ```

## 🏃 Usage

1.  **Run Backend**
    To load real-world retail data for demonstration:
    ```bash
    python load_real_data.py
    ```
    ```bash
    python simulation.py
    ```

2.  **Run the Dashboard**
    ```bash
    streamlit run dashboard.py
    ```

## 📂 Project Structure

-   `dashboard.py`: Main Streamlit application.
-   `simulation.py`: Core logic for the agent simulation loop.
-   `mas/`: Multi-Agent System components (Agents, Utilities). (Note: Adjust if your structure is flat or different)
-   `experiments/`: Scripts for running benchmarks and ablation studies.

## 🤝 Contributing

Contributions are welcome! Please open an issue or submit a pull request.

## 📄 License

[MIT License](LICENSE)


