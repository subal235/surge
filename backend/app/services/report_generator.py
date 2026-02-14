"""
Report Generation Service
Generates detailed validation reports with AI-powered analysis
"""
from typing import Dict, List, Any, Optional
from datetime import datetime
import os
from openai import AsyncOpenAI
import google.generativeai as genai

class ReportGenerator:
    """Generates detailed validation reports using LLMs"""

    def __init__(self, provider: str = "openai"):
        """
        Initialize report generator

        Args:
            provider: "openai" or "gemini"
        """
        self.provider = provider

        if provider == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                self.client = AsyncOpenAI(api_key=api_key)
            else:
                self.client = None
        elif provider == "gemini":
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                genai.configure(api_key=api_key)
                self.model = genai.GenerativeModel('gemini-1.5-flash')
            else:
                self.model = None
        else:
            raise ValueError(f"Unsupported provider: {provider}")

    async def generate_report(
        self,
        run_data: Dict[str, Any],
        telemetry_data: List[Dict[str, Any]],
        events: List[Dict[str, Any]],
        score: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate comprehensive validation report

        Args:
            run_data: Run metadata
            telemetry_data: List of telemetry snapshots
            events: List of events that occurred
            score: Trust score breakdown

        Returns:
            Detailed report with analysis and recommendations
        """

        # Build context for LLM
        context = self._build_context(run_data, telemetry_data, events, score)

        # Generate analysis using LLM
        if self.provider == "openai" and self.client:
            analysis = await self._generate_with_openai(context)
        elif self.provider == "gemini" and self.model:
            analysis = await self._generate_with_gemini(context)
        else:
            # Fallback to rule-based analysis
            analysis = self._generate_rule_based(context)

        # Structure the report
        report = {
            "run_id": run_data["id"],
            "robot_id": run_data["robot_id"],
            "generated_at": datetime.utcnow().isoformat(),
            "llm_provider": self.provider,
            "summary": {
                "duration_seconds": (datetime.fromisoformat(run_data.get("completed_at", datetime.utcnow().isoformat())) -
                                   datetime.fromisoformat(run_data["started_at"])).total_seconds() if run_data.get("completed_at") else 0,
                "total_events": len(events),
                "critical_events": len([e for e in events if e["severity"] == "critical"]),
                "trust_score": score["overall_score"],
                "status": run_data["status"]
            },
            "trust_score_breakdown": {
                "overall": score["overall_score"],
                "safety": score["safety_score"],
                "recovery": score["recovery_score"],
                "efficiency": score["efficiency_score"],
                "communication": score["communication_score"],
                "recommendation": score["recommendation"]
            },
            "analysis": analysis,
            "edge_cases_tested": self._extract_edge_cases(events),
            "telemetry_summary": self._summarize_telemetry(telemetry_data)
        }

        return report

    def _build_context(
        self,
        run_data: Dict[str, Any],
        telemetry_data: List[Dict[str, Any]],
        events: List[Dict[str, Any]],
        score: Dict[str, Any]
    ) -> str:
        """Build context string for LLM analysis"""

        context = f"""# Autonomous Robot Validation Report

## Run Information
- Robot ID: {run_data['robot_id']}
- Status: {run_data['status']}
- Started: {run_data['started_at']}

## Trust Score (0-100)
- Overall: {score['overall_score']:.1f}
- Safety: {score['safety_score']:.1f}
- Recovery: {score['recovery_score']:.1f}
- Efficiency: {score['efficiency_score']:.1f}
- Communication: {score['communication_score']:.1f}

## Events ({len(events)} total)
"""

        # Add event summary
        critical_events = [e for e in events if e["severity"] == "critical"]
        high_events = [e for e in events if e["severity"] == "high"]

        if critical_events:
            context += f"\n### Critical Events ({len(critical_events)}):\n"
            for event in critical_events[:5]:  # Top 5
                context += f"- {event['event_type']}\n"

        if high_events:
            context += f"\n### High Severity Events ({len(high_events)}):\n"
            for event in high_events[:5]:  # Top 5
                context += f"- {event['event_type']}\n"

        # Add telemetry insights
        if telemetry_data:
            last_telemetry = telemetry_data[-1]
            context += f"\n## Final State\n"
            context += f"- Battery: {last_telemetry.get('battery', 0):.1f}%\n"
            context += f"- Position: ({last_telemetry.get('position', {}).get('x', 0):.2f}, "
            context += f"{last_telemetry.get('position', {}).get('y', 0):.2f})\n"
            context += f"- Task: {last_telemetry.get('current_task', 'unknown')}\n"

        return context

    async def _generate_with_openai(self, context: str) -> Dict[str, Any]:
        """Generate analysis using OpenAI"""

        prompt = f"""{context}

Based on this validation run, provide a detailed analysis in JSON format:

{{
  "executive_summary": "2-3 sentence overview of robot performance",
  "strengths": ["strength 1", "strength 2", "strength 3"],
  "weaknesses": ["weakness 1", "weakness 2", "weakness 3"],
  "critical_failures": ["failure 1", "failure 2"] or [],
  "improvement_recommendations": [
    {{"area": "area name", "recommendation": "specific recommendation", "priority": "high/medium/low"}},
    ...
  ],
  "deployment_readiness": "ready/needs_improvement/not_ready",
  "deployment_recommendation": "Detailed recommendation about deployment"
}}"""

        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an expert robotics validation analyst. Analyze the test results and provide actionable insights."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.7,
                timeout=30.0  # 30 second timeout to prevent hanging
            )

            import json
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            print(f"OpenAI error: {e}")
            return self._generate_rule_based_dict(context)

    async def _generate_with_gemini(self, context: str) -> Dict[str, Any]:
        """Generate analysis using Google Gemini"""

        prompt = f"""{context}

Based on this validation run, provide a detailed analysis in JSON format:

{{
  "executive_summary": "2-3 sentence overview of robot performance",
  "strengths": ["strength 1", "strength 2", "strength 3"],
  "weaknesses": ["weakness 1", "weakness 2", "weakness 3"],
  "critical_failures": ["failure 1", "failure 2"] or [],
  "improvement_recommendations": [
    {{"area": "area name", "recommendation": "specific recommendation", "priority": "high/medium/low"}},
    ...
  ],
  "deployment_readiness": "ready/needs_improvement/not_ready",
  "deployment_recommendation": "Detailed recommendation about deployment"
}}

Return ONLY valid JSON, no markdown formatting."""

        try:
            response = await self.model.generate_content_async(prompt)
            import json
            # Remove markdown code blocks if present
            text = response.text.strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            return json.loads(text.strip())
        except Exception as e:
            print(f"Gemini error: {e}")
            return self._generate_rule_based_dict(context)

    def _generate_rule_based(self, context: str) -> str:
        """Fallback rule-based analysis (returns string)"""
        return """
**Executive Summary:**
Validation run completed. Review the trust score breakdown and events for detailed analysis.

**Key Findings:**
- Trust score calculated based on safety, recovery, efficiency, and communication metrics
- All stress tests and edge cases documented in the events log
- Refer to telemetry data for detailed performance metrics

**Recommendations:**
- Review critical and high-severity events
- Analyze trust score components for improvement areas
- Consider additional stress testing for edge cases
"""

    def _generate_rule_based_dict(self, context: str) -> Dict[str, Any]:
        """Fallback rule-based analysis (returns dict)"""
        return {
            "executive_summary": "Validation run completed with automated stress testing. Review detailed metrics for performance assessment.",
            "strengths": [
                "Successfully completed validation run",
                "Telemetry streaming functional",
                "Stress injection system operational"
            ],
            "weaknesses": [
                "AI analysis unavailable - API key not configured",
                "Limited behavioral insights without LLM analysis"
            ],
            "critical_failures": [],
            "improvement_recommendations": [
                {
                    "area": "AI Analysis",
                    "recommendation": "Configure OPENAI_API_KEY or GEMINI_API_KEY for detailed AI-powered insights",
                    "priority": "medium"
                }
            ],
            "deployment_readiness": "needs_improvement",
            "deployment_recommendation": "Complete validation run shows basic functionality. Configure AI analysis for comprehensive deployment assessment."
        }

    def _extract_edge_cases(self, events: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        """Extract and categorize edge cases from events"""

        edge_cases = []
        stress_types = {}

        for event in events:
            event_type = event["event_type"]
            severity = event["severity"]

            # Group by stress type
            if "sensor" in event_type.lower():
                category = "Sensor Degradation"
            elif "battery" in event_type.lower():
                category = "Power Management"
            elif "communication" in event_type.lower() or "latency" in event_type.lower():
                category = "Communication Failures"
            elif "task" in event_type.lower() or "conflict" in event_type.lower():
                category = "Task Management"
            else:
                category = "General"

            if category not in stress_types:
                stress_types[category] = {"count": 0, "max_severity": severity}

            stress_types[category]["count"] += 1

            # Update max severity
            severity_order = {"low": 1, "medium": 2, "high": 3, "critical": 4}
            if severity_order.get(severity, 0) > severity_order.get(stress_types[category]["max_severity"], 0):
                stress_types[category]["max_severity"] = severity

        # Convert to list
        for category, data in stress_types.items():
            edge_cases.append({
                "category": category,
                "occurrences": data["count"],
                "max_severity": data["max_severity"],
                "tested": True
            })

        return edge_cases

    def _summarize_telemetry(self, telemetry_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize telemetry data"""

        if not telemetry_data:
            return {}

        # Calculate averages and ranges
        batteries = [t.get("battery", 100) for t in telemetry_data if "battery" in t]

        summary = {
            "data_points": len(telemetry_data),
            "battery": {
                "start": batteries[0] if batteries else 100,
                "end": batteries[-1] if batteries else 100,
                "min": min(batteries) if batteries else 100,
                "average": sum(batteries) / len(batteries) if batteries else 100
            }
        }

        # Add position data if available
        if telemetry_data[0].get("position"):
            positions = [t["position"] for t in telemetry_data if "position" in t]
            if positions:
                summary["distance_traveled"] = self._calculate_distance(positions)

        return summary

    def _calculate_distance(self, positions: List[Dict[str, float]]) -> float:
        """Calculate total distance traveled"""
        import math

        total_distance = 0.0
        for i in range(1, len(positions)):
            prev = positions[i-1]
            curr = positions[i]
            dx = curr.get("x", 0) - prev.get("x", 0)
            dy = curr.get("y", 0) - prev.get("y", 0)
            total_distance += math.sqrt(dx*dx + dy*dy)

        return round(total_distance, 2)
