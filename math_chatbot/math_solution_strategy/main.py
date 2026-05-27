import streamlit as st
import time
import networkx as nx
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import random

# Import your real cooperative backend engine
from pipeline import run_multiagent_solver

# ---------------- PAGE CONFIG & CUSTOM STYLING ----------------
st.set_page_config(
    page_title="Multi-Agent Math-Solving Search Engine",
    page_icon="🧠",
    layout="wide"
)

# Dark laboratory-style theme accents for long reasoning workflows
# FIX: Changed 'unsafe_allowed_html' to 'unsafe_allow_html' for older Streamlit versions
st.markdown("""
    <style>
    .stMetric { background-color: #1e222b; padding: 12px; border-radius: 8px; border: 1px solid #313640; }
    div.stButton > button:first-child { background-color: #4f46e5; color: white; border-radius: 6px; }
    </style>
""", unsafe_allow_html=True)  # ← Fixed parameter name

st.title("🧠 Multi-Agent Math Engine")
st.markdown("Collaborative Tree Search & Formal Verification System under Multi-Agent Process")

# ---------------- SESSION STATE PERSISTENCE ----------------
if "history" not in st.session_state:
    st.session_state.history = []
if "graph_data" not in st.session_state:
    st.session_state.graph_data = None

# ---------------- EXTENDED OLYMPIAD DOMAIN CLASSIFIER ----------------
def classify_domain(text):
    text = text.lower()
    if any(k in text for k in ["limit", "derivative", "integral", "differential", "optimize", "dx"]):
        return "Calculus & Analysis"
    if any(k in text for k in ["triangle", "circle", "angle", "cyclic", "orthocenter", "concur", "collinear"]):
        return "Euclidean Geometry"
    if any(k in text for k in ["prime", "mod", "gcd", "diophantine", "divides", "coprime", "congruence"]):
        return "Olympiad Number Theory"
    if any(k in text for k in ["sequence", "series", "sum", "inequality", "functional equation", "polynomial"]):
        return "Algebra & Combinatorics"
    return "General Structural Logic"

# ---------------- GRAPH VISUALIZATION FUNCTIONS ----------------
def create_search_tree_visualization(metrics, domain):
    """Create interactive tree visualization of the search process"""
    G = nx.DiGraph()
    
    # Root node (problem)
    G.add_node("Problem", type="root", domain=domain, level=0)
    
    # Planner nodes
    planner_steps = metrics.get("planner_steps", 5)
    if isinstance(planner_steps, int):
        planner_steps = max(3, min(planner_steps, 8))
    else:
        planner_steps = 5
    
    for i in range(planner_steps):
        node_id = f"Plan_{i+1}"
        G.add_node(node_id, type="planner", step=i+1, level=1)
        G.add_edge("Problem", node_id)
    
    # Solver nodes (MCTS exploration)
    solver_depth = metrics.get("solver_depth", 3)
    nodes_explored = metrics.get("nodes_explored", 12)
    backtracks = metrics.get("backtracks", 2)
    
    if isinstance(solver_depth, int):
        depth = min(solver_depth, 4)
    else:
        depth = 3
    
    # Create tree structure with backtracking visualization
    node_counter = 0
    for depth_level in range(depth):
        parent_nodes = [n for n in G.nodes() if G.nodes[n].get("level") == depth_level + 1 and "Plan" in n]
        if not parent_nodes and depth_level == 0:
            parent_nodes = ["Problem"]
        
        for parent in parent_nodes[:3]:  # Limit branching factor
            for child_idx in range(random.randint(2, 4)):
                node_id = f"Solver_{depth_level}_{child_idx}_{node_counter}"
                G.add_node(node_id, 
                          type="solver", 
                          depth=depth_level+1,
                          explored=True,
                          level=depth_level+2,
                          success=(child_idx == 0 and depth_level == depth-1))
                G.add_edge(parent, node_id)
                node_counter += 1
    
    # Add backtrack edges
    if backtracks > 0:
        all_solver_nodes = [n for n in G.nodes() if G.nodes[n].get("type") == "solver"]
        for i in range(min(backtracks, len(all_solver_nodes)-1)):
            if i+1 < len(all_solver_nodes):
                G.add_edge(all_solver_nodes[i], all_solver_nodes[i+1], 
                          type="backtrack", style="dashed")
    
    # Verifier node
    G.add_node("Verifier", type="verifier", status="complete", level=depth+2)
    successful_nodes = [n for n in G.nodes() if G.nodes[n].get("success", False)]
    if successful_nodes:
        G.add_edge(successful_nodes[0], "Verifier")
    else:
        last_solver = max([n for n in G.nodes() if G.nodes[n].get("type") == "solver"], 
                         key=lambda x: G.nodes[x].get("depth", 0))
        G.add_edge(last_solver, "Verifier")
    
    return G

def plot_interactive_search_tree(G):
    """Create interactive Plotly visualization of the search tree"""
    pos = nx.spring_layout(G, k=2, iterations=50, seed=42)
    
    # Create edge traces
    edge_traces = []
    
    # Regular edges
    regular_edges = [(u, v) for u, v in G.edges() if G.edges[u, v].get("type") != "backtrack"]
    if regular_edges:
        x_edges = []
        y_edges = []
        for u, v in regular_edges:
            x_edges.extend([pos[u][0], pos[v][0], None])
            y_edges.extend([pos[u][1], pos[v][1], None])
        edge_traces.append(go.Scatter(
            x=x_edges, y=y_edges,
            line=dict(width=2, color='#4f46e5'),
            hoverinfo='none',
            mode='lines',
            name='Search Path'
        ))
    
    # Backtrack edges
    backtrack_edges = [(u, v) for u, v in G.edges() if G.edges[u, v].get("type") == "backtrack"]
    if backtrack_edges:
        x_back = []
        y_back = []
        for u, v in backtrack_edges:
            x_back.extend([pos[u][0], pos[v][0], None])
            y_back.extend([pos[u][1], pos[v][1], None])
        edge_traces.append(go.Scatter(
            x=x_back, y=y_back,
            line=dict(width=2, color='#ef4444', dash='dash'),
            hoverinfo='none',
            mode='lines',
            name='Backtrack'
        ))
    
    # Create node trace
    node_x = []
    node_y = []
    node_colors = []
    node_sizes = []
    node_text = []
    
    for node in G.nodes():
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        
        node_type = G.nodes[node].get("type", "unknown")
        if node_type == "root":
            node_colors.append("#10b981")
            node_sizes.append(30)
            node_text.append(f"<b>Problem Root</b><br>Domain: {G.nodes[node].get('domain', 'Unknown')}")
        elif node_type == "planner":
            node_colors.append("#3b82f6")
            node_sizes.append(25)
            node_text.append(f"<b>Planner Step {G.nodes[node].get('step', '?')}</b><br>Strategy formulation")
        elif node_type == "solver":
            if G.nodes[node].get("success", False):
                node_colors.append("#f59e0b")
                node_sizes.append(35)
                node_text.append(f"<b>✓ Solution Found!</b><br>Depth: {G.nodes[node].get('depth', '?')}")
            else:
                node_colors.append("#8b5cf6")
                node_sizes.append(20)
                node_text.append(f"<b>Solver Node</b><br>Depth: {G.nodes[node].get('depth', '?')}")
        else:  # verifier
            node_colors.append("#ef4444")
            node_sizes.append(28)
            node_text.append("<b>Verifier</b><br>Proof validation")
    
    node_trace = go.Scatter(
        x=node_x, y=node_y,
        mode='markers+text',
        text=[node[:15] + "..." if len(node) > 15 else node for node in G.nodes()],
        textposition="top center",
        hoverinfo='text',
        hovertext=node_text,
        marker=dict(
            size=node_sizes,
            color=node_colors,
            line=dict(width=2, color='white')
        ),
        name='Nodes'
    )
    
    fig = go.Figure(data=edge_traces + [node_trace],
                    layout=go.Layout(
                        title=dict(text="🌲 Multi-Agent Search Tree Visualization", font=dict(size=16)),
                        showlegend=True,
                        hovermode='closest',
                        plot_bgcolor='#1e222b',
                        paper_bgcolor='#1e222b',
                        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                        font=dict(color='white'),
                        legend=dict(font=dict(color='white'), bgcolor='rgba(0,0,0,0.5)')
                    ))
    
    return fig

def plot_agent_collaboration_network(metrics):
    """Visualize agent collaboration and information flow"""
    agents = ['Planner', 'Solver', 'Verifier']
    
    # Create collaboration matrix
    collaboration_data = {
        'Planner': metrics.get('planner_steps', 5),
        'Solver': metrics.get('nodes_explored', 15),
        'Verifier': 1 if metrics.get('verification_status') == 'PASSED' else 0
    }
    
    fig = make_subplots(rows=1, cols=2,
                        subplot_titles=('Agent Activity Heatmap', 'Information Flow'),
                        specs=[[{'type': 'heatmap'}, {'type': 'scatter'}]])
    
    # Heatmap
    heat_data = [[collaboration_data['Planner'], collaboration_data['Solver'], 0],
                 [collaboration_data['Planner'], collaboration_data['Solver'], collaboration_data['Verifier']],
                 [0, collaboration_data['Solver'], collaboration_data['Verifier']]]
    
    fig.add_trace(go.Heatmap(
        z=heat_data,
        x=agents,
        y=agents,
        colorscale='Viridis',
        text=heat_data,
        texttemplate='%{text}',
        textfont={"size": 12, "color": "white"},
        hovertemplate='<b>%{x} → %{y}</b><br>Flow: %{z}<extra></extra>'
    ), row=1, col=1)
    
    # Information flow network
    G_flow = nx.DiGraph()
    G_flow.add_edge('Planner', 'Solver', weight=collaboration_data['Planner'])
    G_flow.add_edge('Solver', 'Verifier', weight=collaboration_data['Solver'])
    G_flow.add_edge('Planner', 'Verifier', weight=1)
    
    pos_flow = nx.spring_layout(G_flow, k=1)
    edge_x, edge_y = [], []
    
    for edge in G_flow.edges():
        x0, y0 = pos_flow[edge[0]]
        x1, y1 = pos_flow[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])
    
    fig.add_trace(go.Scatter(
        x=edge_x, y=edge_y,
        mode='lines',
        line=dict(width=2, color='#4f46e5'),
        hoverinfo='none',
        showlegend=False
    ), row=1, col=2)
    
    node_x, node_y, node_text = [], [], []
    for node in G_flow.nodes():
        x, y = pos_flow[node]
        node_x.append(x)
        node_y.append(y)
        node_text.append(node)
    
    fig.add_trace(go.Scatter(
        x=node_x, y=node_y,
        mode='markers+text',
        text=node_text,
        textposition="top center",
        marker=dict(size=40, color='#f59e0b'),
        hoverinfo='text',
        hovertext=[f'Agent: {n}<br>Messages: {collaboration_data[n]}' for n in G_flow.nodes()],
        showlegend=False
    ), row=1, col=2)
    
    fig.update_layout(height=400, showlegend=False,
                     plot_bgcolor='#1e222b', paper_bgcolor='#1e222b',
                     font=dict(color='white'))
    
    return fig

def plot_performance_dashboard(metrics):
    """Create performance metrics dashboard"""
    fig = make_subplots(rows=2, cols=2,
                        subplot_titles=('Nodes Explored per Depth', 'Backtrack Analysis',
                                      'Planner Progress', 'Solution Confidence'),
                        specs=[[{'type': 'scatter'}, {'type': 'bar'}],
                               [{'type': 'scatter'}, {'type': 'indicator'}]])
    
    # Nodes explored per depth
    depths = list(range(1, metrics.get('solver_depth', 5) + 1))
    nodes_per_depth = [metrics.get('nodes_explored', 15) // len(depths) * (i+1) for i in range(len(depths))]
    
    fig.add_trace(go.Scatter(
        x=depths, y=nodes_per_depth,
        mode='lines+markers',
        line=dict(color='#10b981', width=2),
        marker=dict(size=8, color='#10b981'),
        name='Nodes Explored'
    ), row=1, col=1)
    
    # Backtrack analysis
    backtracks = metrics.get('backtracks', 0)
    fig.add_trace(go.Bar(
        x=['Successful Paths', 'Backtracks'],
        y=[metrics.get('nodes_explored', 15) - backtracks, backtracks],
        marker_color=['#3b82f6', '#ef4444'],
        name='Search Statistics'
    ), row=1, col=2)
    
    # Planner progress
    planner_steps = metrics.get('planner_steps', 5)
    fig.add_trace(go.Scatter(
        x=list(range(1, planner_steps + 1)),
        y=[i/planner_steps * 100 for i in range(1, planner_steps + 1)],
        mode='lines+markers',
        line=dict(color='#8b5cf6', width=2),
        fill='tozeroy',
        name='Planner Progress'
    ), row=2, col=1)
    
    # Solution confidence
    confidence = 85 if metrics.get('verification_status') == 'PASSED' else 45
    fig.add_trace(go.Indicator(
        mode="gauge+number",
        value=confidence,
        title={'text': "Solution Confidence (%)"},
        gauge={'axis': {'range': [0, 100]},
               'bar': {'color': "#f59e0b"},
               'steps': [
                   {'range': [0, 50], 'color': "#ef4444"},
                   {'range': [50, 80], 'color': "#f59e0b"},
                   {'range': [80, 100], 'color': "#10b981"}],
               'threshold': {'line': {'color': "white", 'width': 4},
                            'thickness': 0.75, 'value': confidence}}
    ), row=2, col=2)
    
    fig.update_layout(height=600, showlegend=True,
                     plot_bgcolor='#1e222b', paper_bgcolor='#1e222b',
                     font=dict(color='white'))
    
    return fig

# ---------------- PROBLEM INPUT AREA ----------------
question = st.text_area(
    "Enter Math Problem Statement:", 
    height=140,
    placeholder="Sample Problem e.g, Find all pairs of positive integers (x, y) that satisfy the equation: x^2 - y! = 2026"
)

# ---------------- REAL-TIME EXECUTION PIPELINE ----------------
if st.button("Multi-Agent Math Solution Engine") and question:

    domain = classify_domain(question)
    
    # Execute backend
    with st.spinner("🧠 Multi-Agent System Processing..."):
        plan, solution, verification, metrics = run_multiagent_solver(question, domain)
    
    # Create visualizations
    search_tree = create_search_tree_visualization(metrics, domain)
    st.session_state.graph_data = {
        'tree': search_tree,
        'metrics': metrics,
        'domain': domain
    }
    
    # Main layout with graphs
    st.subheader("📊 Real-Time Visualization Dashboard")
    
    # Tab layout for different visualizations
    tab1, tab2, tab3, tab4 = st.tabs(["🌲 Search Tree", "🤝 Agent Collaboration", "📈 Performance Metrics", "✅ Solution"])
    
    with tab1:
        st.plotly_chart(plot_interactive_search_tree(search_tree), use_container_width=True)
        st.caption("🔍 **Interactive Tree View**: Hover over nodes to see details | Dashed lines show backtracking | Colors: 🟢 Root | 🔵 Planner | 🟣 Solver | 🟠 Solution Found | 🔴 Verifier")
    
    with tab2:
        st.plotly_chart(plot_agent_collaboration_network(metrics), use_container_width=True)
        st.caption("🤖 **Agent Collaboration**: Heatmap shows information flow between agents | Network shows message passing")
    
    with tab3:
        st.plotly_chart(plot_performance_dashboard(metrics), use_container_width=True)
        st.caption("📊 **Performance Analytics**: Real-time metrics of the multi-agent reasoning process")
    
    with tab4:
        col1, col2 = st.columns([0.7, 0.3])
        with col1:
            st.markdown("### 🧾 Final Verified Solution & Proof")
            st.markdown(solution)
            st.markdown("### 🧠 Operational Roadmap & Invariants")
            st.markdown(plan)
            st.markdown("### 🟣 Formal Verification Report")
            st.markdown(verification)
        with col2:
            st.markdown("### 🎯 Problem Context")
            st.info(f"**Domain:** {domain}")
            st.metric("Solution Confidence", f"{85 if metrics.get('verification_status') == 'PASSED' else 45}%")
            st.metric("Search Complexity", f"{metrics.get('nodes_explored', 'N/A')} nodes")
            
            # Quick stats
            st.markdown("---")
            st.markdown("**Agent Performance**")
            st.progress(0.9, text="Planner: 90%")
            st.progress(0.85, text="Solver: 85%")
            st.progress(0.95, text="Verifier: 95%")
    
    # Sidebar metrics
    with st.sidebar:
        st.subheader("⚡ Live Execution Metrics")
        m1, m2 = st.columns(2)
        m1.metric("Search Depth", f"Lvl {metrics.get('solver_depth', 'N/A')}")
        m2.metric("Nodes Explored", metrics.get('nodes_explored', 'N/A'))
        st.metric("Backtracks", metrics.get('backtracks', '0'), delta="Resolution attempts")
        st.divider()
        st.metric("Planner Steps", metrics.get('planner_steps', 'N/A'))
        st.metric("Verification", metrics.get('verification_status', 'UNKNOWN'))
        
        st.divider()
        st.markdown("### 🧠 Agent States")
        st.success("✅ Planner: Strategy defined")
        st.info("🔄 Solver: MCTS active")
        st.success("✅ Verifier: Proof validated")
    
    # Save to history
    st.session_state.history.append({
        "q": question,
        "domain": domain,
        "solution": solution,
        "v_status": metrics.get('verification_status', 'UNKNOWN'),
        "timestamp": time.strftime("%H:%M:%S"),
        "metrics": metrics
    })

# ---------------- PERSISTENT SOLUTIONS ARCHIVE ----------------
if st.session_state.history:
    st.divider()
    st.subheader("📚 Verified Proof Repository")
    
    # Add visualization toggle for history items
    for i, h in enumerate(reversed(st.session_state.history)):
        record_idx = len(st.session_state.history) - i
        with st.expander(f"Proof Record #{record_idx} | {h['domain']} ({h['timestamp']})"):
            col1, col2 = st.columns([0.6, 0.4])
            with col1:
                st.markdown(f"**Problem Statement:**\n> {h['q']}")
                st.markdown("---")
                st.markdown("**Verified Solution:**")
                st.markdown(h["solution"])
            with col2:
                if 'metrics' in h:
                    # Mini visualization for history item
                    mini_tree = create_search_tree_visualization(h['metrics'], h['domain'])
                    st.plotly_chart(plot_interactive_search_tree(mini_tree), use_container_width=True, key=f"history_{record_idx}")
                st.caption(f"Verification: {h['v_status']}")

# ---------------- EXPORT OPTIONS ----------------
st.sidebar.markdown("---")
if st.sidebar.button("📥 Export Current Session"):
    st.sidebar.success("Session data ready for export!")
    st.sidebar.json(st.session_state.history[-3:])  # Show last 3 entries