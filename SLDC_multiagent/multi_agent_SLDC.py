import streamlit as st
import time

# =================================================================
# 1. PROJECT STATE
# =================================================================
class ProjectState:
    def __init__(self, request):
        self.request = request
        self.mode = "GENERIC"  
        self.features = []
        self.code = ""
        self.sample_result = "" 
        self.logs = []

    def add_log(self, agent, msg):
        self.logs.append(f"**[{agent}]** {msg}")

# =================================================================
# 2. UPDATED AGENTS
# =================================================================

class ArchitectAgent:
    def run(self, state):
        state.add_log("ARCHITECT", f"Analyzing command: '{state.request}'")
        req = state.request.lower()

        # Logic for Statistics/Estimation
        if any(word in req for word in ["estimate", "usage", "stats", "cigarette", "population"]):
            state.mode = "STATISTICAL_ESTIMATION"
            state.features.append("Data Modeling")
            if "japan" in req: state.features.append("Region: Japan")
        
        # Logic for System Monitoring
        elif any(word in req for word in ["cpu", "ram", "monitor", "system"]):
            state.mode = "SYSTEM_MONITOR"
            state.features.append("Telemetry")

        # Logic for Weather (Phnom Penh Context)
        elif any(word in req for word in ["weather", "forecast", "climate"]):
            state.mode = "ENVIRONMENTAL"
            state.features.append("API Integration")
        
        else:
            state.mode = "GENERIC"
            state.features.append("Standard Logic")
        
        state.add_log("ARCHITECT", f"System Mode identified: {state.mode}")

class DeveloperAgent:
    def run(self, state):
        state.add_log("DEVELOPER", f"Synthesizing {state.mode} module...")
        
        if state.mode == "STATISTICAL_ESTIMATION":
            state.code = (
                "def estimate_usage():\n"
                "    # Parameters based on 2026 Japan Health Data\n"
                "    smoking_rate = 0.139\n"
                "    population = 123000000\n"
                "    avg_per_day = 15\n\n"
                "    total_daily = (population * smoking_rate) * avg_per_day\n"
                "    print(f'Estimated Daily Consumption: {total_daily:,.0f} cigarettes')\n\n"
                "if __name__ == '__main__':\n"
                "    estimate_usage()"
            )
        elif state.mode == "SYSTEM_MONITOR":
            state.code = "import psutil\nprint(f'CPU: {psutil.cpu_percent(1)}%')\nprint(f'RAM: {psutil.virtual_memory().percent}%')"
        else:
            state.code = f"print('Executing generic task: {state.request}')"

class SimulatorAgent:
    def run(self, state):
        state.add_log("SIMULATOR", "Generating reference sample output...")
        if state.mode == "STATISTICAL_ESTIMATION":
            state.sample_result = (
                "$ python estimator.py\n"
                "--- Japan Cigarette Usage Stats (2026) ---\n"
                "Estimated Smokers: 17.1 Million\n"
                "Avg Daily Intensity: 15 units/smoker\n"
                "Total Daily Market: ~256 Million Units\n"
                "Note: 38% of usage is now Heated Tobacco Products (HTP)."
            )
        elif state.mode == "SYSTEM_MONITOR":
            state.sample_result = "$ python monitor.py\nCPU: 12.5%\nRAM: 58.2%\nStatus: OK"
        else:
            state.sample_result = f"$ python script.py\nTask: {state.request}\nStatus: Completed."

# =================================================================
# 3. STREAMLIT UI
# =================================================================
def main():
    st.set_page_config(page_title="Multi-Agent SDLC", layout="wide")
    st.title("⚙️ Adaptive Multi-Agent Pipeline")
    
    prompt = st.text_input("Command Prompt Request:", placeholder="Try 'estimate Japanese cigarette usage'")

    if st.button("Execute Pipeline", type="primary"):
        if not prompt:
            st.warning("Please enter a command.")
            return

        state = ProjectState(prompt)
        agents = [ArchitectAgent(), DeveloperAgent(), SimulatorAgent()]
        
        with st.status("Agents Collaborating...") as status:
            for agent in agents:
                agent.run(state)
                st.write(state.logs[-1])
                time.sleep(0.3)
            status.update(label="Build Successful", state="complete")

        st.divider()
        col1, col2 = st.columns([2, 1])
        with col1:
            st.subheader("📄 Generated Source Code")
            st.code(state.code, language="python")
            st.subheader("📊 Reference Sample Result")
            st.code(state.sample_result, language="bash")
        with col2:
            st.subheader("🛠 Build Metadata")
            st.info(f"**Mode:** {state.mode}")
            for f in state.features:
                st.write(f"- {f}")

if __name__ == "__main__":
    main()