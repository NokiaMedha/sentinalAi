# SentinalAI
**SentinelAI** is an AI-powered disaster response platform that uses multiple autonomous agents to analyze emergencies, prioritize rescue requests, recommend shelters and hospitals, and generate safe evacuation plans in real time, helping authorities respond faster and save lives during disasters.

## Final Demo Flow

The Command Agent executes the following pipeline:

1. Emergency appears
2. Risk score generated
3. Agents activated
4. Hospital selected
5. Shelter selected
6. Route generated
7. Command Agent creates action plan
8. Explainability panel shows reasoning

This flow is implemented in `agents/command_agent.py`, where the system runs the scoring engine, rescue agent, medical agent, shelter agent, logistics agent, and explainability agent in sequence.
