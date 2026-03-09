from crewai import Crew
from .agents import build_agents
from .tasks import build_tasks

def run_crew(doc_input):
    agents = build_agents()
    tasks = build_tasks(doc_input, agents)

    crew = Crew(
        agents=list(agents),
        tasks=tasks,
        verbose=True
    )

    final_result = crew.kickoff()

    # Collect each task output (safe: handles different CrewAI versions)
    task_outputs = []
    for idx, t in enumerate(tasks, start=1):
        out = getattr(t, "output", None)
        raw = None
        if out is not None:
            raw = getattr(out, "raw", None) or str(out)
        task_outputs.append({
            "task_index": idx,
            "agent_role": getattr(t.agent, "role", "unknown"),
            "raw_output": raw
        })

    return {
        "final_output": str(final_result),
        "task_outputs": task_outputs
    }