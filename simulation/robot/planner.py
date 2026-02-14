"""
Robot decision planner - AI-driven autonomy
"""
import logging
from typing import Dict, Any, Optional, List
from openai import OpenAI
import json

logger = logging.getLogger(__name__)


class AutonomyPlanner:
    """
    AI-driven decision planner for robot autonomy

    Uses OpenAI to make high-level decisions and plan actions
    """

    def __init__(self, config, use_ai: bool = True):
        self.config = config
        self.use_ai = use_ai

        if use_ai and config.openai_api_key:
            self.client = OpenAI(api_key=config.openai_api_key)
        else:
            self.client = None
            logger.warning("OpenAI not configured, using rule-based planning")

        self.current_task = None
        self.task_queue = []
        self.plan = []

    def plan_action(
        self,
        sensor_data: Dict[str, Any],
        current_task: Optional[str] = None,
        context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Plan next action based on sensor data and current task

        Returns:
            {
                "decision": "navigate_to_shelf" | "pick_item" | "avoid_obstacle" | "recharge",
                "confidence": 0.0-1.0,
                "parameters": {...},
                "reasoning": "explanation"
            }
        """
        if self.use_ai and self.client:
            return self._ai_planning(sensor_data, current_task, context)
        else:
            return self._rule_based_planning(sensor_data, current_task)

    def _ai_planning(
        self,
        sensor_data: Dict[str, Any],
        current_task: Optional[str],
        context: Optional[Dict]
    ) -> Dict[str, Any]:
        """
        Use OpenAI to plan actions
        """
        # Build prompt for AI
        prompt = self._build_planning_prompt(sensor_data, current_task, context)

        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system",
                        "content": """You are an autonomous warehouse robot planning system.
Given sensor data and current task, decide the next action.

Return JSON:
{
    "decision": "action_name",
    "confidence": 0.0-1.0,
    "parameters": {},
    "reasoning": "brief explanation"
}

Available actions:
- navigate_to_target: Move to a target location
- pick_item: Pick up an item
- avoid_obstacle: Avoid detected obstacle
- wait: Wait for obstacle to clear
- recharge: Go to charging station
- request_help: Escalate to human"""
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=500
            )

            # Parse AI response
            content = response.choices[0].message.content
            decision = json.loads(content)

            logger.info(f"AI decision: {decision['decision']} (confidence: {decision['confidence']})")
            return decision

        except Exception as e:
            logger.error(f"AI planning failed: {e}, falling back to rule-based")
            return self._rule_based_planning(sensor_data, current_task)

    def _build_planning_prompt(
        self,
        sensor_data: Dict[str, Any],
        current_task: Optional[str],
        context: Optional[Dict]
    ) -> str:
        """Build prompt for AI planner"""
        sensors = sensor_data.get("sensors", {})
        proximity = sensors.get("proximity", [])
        battery = sensors.get("battery", 100.0)

        min_proximity = min(proximity) if proximity else 999.0

        prompt = f"""
Current Task: {current_task or "None"}
Battery Level: {battery:.1f}%
Minimum Proximity: {min_proximity:.2f}m

Proximity Sensors (8 directions): {[f"{d:.2f}m" for d in proximity]}

Position: {sensor_data.get("position", {})}
"""

        if context:
            prompt += f"\nAdditional Context: {json.dumps(context)}"

        return prompt

    def _rule_based_planning(
        self,
        sensor_data: Dict[str, Any],
        current_task: Optional[str]
    ) -> Dict[str, Any]:
        """
        Fallback rule-based planning
        """
        sensors = sensor_data.get("sensors", {})
        proximity = sensors.get("proximity", [])
        battery = sensors.get("battery", 100.0)

        min_proximity = min(proximity) if proximity else 999.0

        # Rule 1: Low battery
        if battery < 20.0:
            return {
                "decision": "recharge",
                "confidence": 0.95,
                "parameters": {"target": "charging_station"},
                "reasoning": "Battery critically low"
            }

        # Rule 2: Obstacle very close
        if min_proximity < 0.5:
            return {
                "decision": "avoid_obstacle",
                "confidence": 0.90,
                "parameters": {"min_distance": min_proximity},
                "reasoning": "Obstacle too close, avoiding"
            }

        # Rule 3: Continue current task
        if current_task:
            return {
                "decision": "continue_task",
                "confidence": 0.80,
                "parameters": {"task": current_task},
                "reasoning": f"Continuing task: {current_task}"
            }

        # Rule 4: Default navigation
        return {
            "decision": "navigate_to_target",
            "confidence": 0.70,
            "parameters": {"target": "next_waypoint"},
            "reasoning": "No specific task, navigating to next waypoint"
        }

    def assign_task(self, task: str):
        """Assign a new task to the robot"""
        self.current_task = task
        logger.info(f"Task assigned: {task}")

    def complete_task(self):
        """Mark current task as complete"""
        logger.info(f"Task completed: {self.current_task}")
        self.current_task = None

    def evaluate_decision_safety(
        self,
        decision: Dict[str, Any],
        sensor_data: Dict[str, Any]
    ) -> bool:
        """
        Evaluate if a decision is safe to execute

        Returns: True if safe, False if unsafe
        """
        sensors = sensor_data.get("sensors", {})
        proximity = sensors.get("proximity", [])
        min_proximity = min(proximity) if proximity else 999.0

        # Check decision safety
        if decision["decision"] == "navigate_to_target":
            # Don't navigate if obstacle is too close
            if min_proximity < 0.3:
                logger.warning("Unsafe decision: trying to navigate with obstacle too close")
                return False

        if decision["confidence"] < self.config.confidence_threshold:
            logger.warning(f"Low confidence decision: {decision['confidence']}")
            # Still execute but log warning

        return True


class TaskManager:
    """Manages task queue and execution"""

    def __init__(self):
        self.task_queue: List[str] = []
        self.current_task: Optional[str] = None
        self.completed_tasks: List[str] = []

    def add_task(self, task: str):
        """Add task to queue"""
        self.task_queue.append(task)
        logger.info(f"Task added to queue: {task}")

    def get_next_task(self) -> Optional[str]:
        """Get next task from queue"""
        if self.task_queue:
            self.current_task = self.task_queue.pop(0)
            logger.info(f"Starting task: {self.current_task}")
            return self.current_task
        return None

    def complete_current_task(self):
        """Mark current task as complete"""
        if self.current_task:
            self.completed_tasks.append(self.current_task)
            logger.info(f"Task completed: {self.current_task}")
            self.current_task = None

    def clear_queue(self):
        """Clear all pending tasks"""
        self.task_queue = []
        logger.info("Task queue cleared")
