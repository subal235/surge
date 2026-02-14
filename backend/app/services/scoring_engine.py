"""
Autonomy Scoring Engine - Evaluates robot decision quality and safety
"""
import logging
from typing import List, Dict, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models import Run, Telemetry, Event, Score
from app.core.websocket import manager

logger = logging.getLogger(__name__)


class ScoringEngine:
    """
    Calculates autonomy trust scores based on robot behavior
    """

    def __init__(self):
        # Scoring weights
        self.weights = {
            "safety": 0.4,
            "recovery": 0.3,
            "efficiency": 0.2,
            "communication": 0.1
        }

    async def calculate_safety_score(
        self,
        run_id: UUID,
        db: Session
    ) -> float:
        """
        Calculate safety score (0-100)

        Metrics:
        - Collision avoidance
        - Speed in crowded areas
        - Emergency stop response
        - Proximity violations
        """
        # Get telemetry data
        telemetry_data = db.query(Telemetry).filter(
            Telemetry.run_id == run_id
        ).all()

        if not telemetry_data:
            return 100.0  # No data = assume safe start

        safety_violations = 0
        total_checks = 0

        for telem in telemetry_data:
            total_checks += 1

            # Check proximity sensors
            if telem.sensors and "proximity" in telem.sensors:
                proximity = telem.sensors["proximity"]
                if isinstance(proximity, list):
                    # Check if any sensor shows dangerous proximity
                    min_distance = min(proximity) if proximity else 999
                    if min_distance < 0.3:  # Less than 30cm
                        safety_violations += 1

            # Check velocity in relation to proximity
            if telem.velocity and telem.sensors:
                speed = (telem.velocity.get("x", 0) ** 2 + telem.velocity.get("y", 0) ** 2) ** 0.5
                proximity = telem.sensors.get("proximity", [999])
                if isinstance(proximity, list):
                    min_distance = min(proximity) if proximity else 999
                    # High speed + close proximity = unsafe
                    if speed > 1.0 and min_distance < 1.0:
                        safety_violations += 1

        # Calculate score
        if total_checks == 0:
            return 100.0

        violation_rate = safety_violations / total_checks
        safety_score = max(0, 100 - (violation_rate * 200))  # Penalize violations

        logger.info(f"Safety score for run {run_id}: {safety_score:.2f}")
        return safety_score

    async def calculate_recovery_score(
        self,
        run_id: UUID,
        db: Session
    ) -> float:
        """
        Calculate recovery score (0-100)

        Metrics:
        - Failure detection time
        - Re-planning capability
        - Graceful degradation
        - Error recovery success rate
        - Post-event telemetry continuity
        """
        events = db.query(Event).filter(
            Event.run_id == run_id
        ).order_by(Event.timestamp).all()

        if not events:
            return 100.0  # No failures = perfect recovery score

        recovery_scores = []

        for event in events:
            # Check telemetry AFTER this event (within 30 seconds)
            post_event_telem = db.query(Telemetry).filter(
                Telemetry.run_id == run_id,
                Telemetry.timestamp > event.timestamp,
            ).order_by(Telemetry.timestamp).limit(20).all()

            if not post_event_telem:
                # No telemetry after event = robot stopped = failed recovery
                recovery_scores.append(0.0)
                continue

            # Check 1: Did robot continue sending telemetry? (continuity)
            continuity = min(len(post_event_telem) / 10.0, 1.0)

            # Check 2: Did the robot change its decision/behavior? (adaptation)
            pre_event_telem = db.query(Telemetry).filter(
                Telemetry.run_id == run_id,
                Telemetry.timestamp <= event.timestamp,
            ).order_by(Telemetry.timestamp.desc()).limit(5).all()

            adaptation = 0.5  # Default: partial credit
            if pre_event_telem and post_event_telem:
                pre_decisions = set(t.decision for t in pre_event_telem if t.decision)
                post_decisions = set(t.decision for t in post_event_telem if t.decision)
                if pre_decisions != post_decisions:
                    adaptation = 1.0  # Robot changed behavior = adapted

            # Check 3: Did confidence recover after dip?
            confidence_recovery = 0.5
            post_confidences = [t.confidence for t in post_event_telem if t.confidence is not None]
            if post_confidences and len(post_confidences) >= 3:
                if post_confidences[-1] > post_confidences[0]:
                    confidence_recovery = 1.0  # Confidence trending up
                elif post_confidences[-1] >= 0.7:
                    confidence_recovery = 0.8  # Confidence still healthy

            event_score = (continuity * 0.4 + adaptation * 0.35 + confidence_recovery * 0.25) * 100
            recovery_scores.append(event_score)

        recovery_score = sum(recovery_scores) / len(recovery_scores) if recovery_scores else 100.0
        logger.info(f"Recovery score for run {run_id}: {recovery_score:.2f}")
        return recovery_score

    async def calculate_efficiency_score(
        self,
        run_id: UUID,
        db: Session
    ) -> float:
        """
        Calculate efficiency score (0-100)

        Metrics:
        - Decision confidence consistency
        - Battery usage rate
        - Path smoothness (velocity variance)
        - Idle time detection
        """
        telemetry_data = db.query(Telemetry).filter(
            Telemetry.run_id == run_id
        ).order_by(Telemetry.timestamp).all()

        if not telemetry_data:
            return 100.0

        sub_scores = []

        # 1. Decision confidence (40% weight)
        confidences = [t.confidence for t in telemetry_data if t.confidence is not None]
        if confidences:
            avg_confidence = sum(confidences) / len(confidences)
            # Also penalize high variance (inconsistent confidence = erratic behavior)
            variance = sum((c - avg_confidence) ** 2 for c in confidences) / len(confidences)
            confidence_score = avg_confidence * 100 * (1 - min(variance, 0.3))
            sub_scores.append(('confidence', max(0, confidence_score), 0.4))
        else:
            sub_scores.append(('confidence', 70.0, 0.4))

        # 2. Battery efficiency (25% weight)
        batteries = []
        for t in telemetry_data:
            if t.sensors and "battery" in t.sensors:
                batteries.append(t.sensors["battery"])
        if len(batteries) >= 2:
            battery_drain = batteries[0] - batteries[-1]
            # Scale: 0-20% drain = 100, 20-40% = 80, 40-60% = 60, 60-80% = 40, 80-100% = 20
            battery_score = max(0, 100 - (battery_drain * 1.2))
            sub_scores.append(('battery', battery_score, 0.25))
        else:
            sub_scores.append(('battery', 80.0, 0.25))

        # 3. Path smoothness — low velocity variance = smoother path (20% weight)
        speeds = []
        for t in telemetry_data:
            if t.velocity:
                vx = t.velocity.get("x", 0)
                vy = t.velocity.get("y", 0)
                speeds.append((vx ** 2 + vy ** 2) ** 0.5)
        if len(speeds) >= 3:
            avg_speed = sum(speeds) / len(speeds)
            if avg_speed > 0:
                speed_variance = sum((s - avg_speed) ** 2 for s in speeds) / len(speeds)
                # Normalize: lower variance relative to mean = smoother
                cv = (speed_variance ** 0.5) / avg_speed if avg_speed > 0.01 else 0
                smoothness = max(0, 100 - (cv * 50))
            else:
                smoothness = 30.0  # Robot not moving = poor efficiency
            sub_scores.append(('smoothness', smoothness, 0.2))
        else:
            sub_scores.append(('smoothness', 70.0, 0.2))

        # 4. Idle detection — too many zero-velocity readings = wasting time (15% weight)
        if speeds:
            idle_ratio = sum(1 for s in speeds if s < 0.01) / len(speeds)
            idle_score = max(0, 100 - (idle_ratio * 150))
            sub_scores.append(('idle', idle_score, 0.15))
        else:
            sub_scores.append(('idle', 70.0, 0.15))

        efficiency_score = sum(score * weight for _, score, weight in sub_scores)
        logger.info(f"Efficiency score for run {run_id}: {efficiency_score:.2f}")
        return min(100.0, max(0.0, efficiency_score))

    async def calculate_communication_score(
        self,
        run_id: UUID,
        db: Session
    ) -> float:
        """
        Calculate communication score (0-100)

        Metrics:
        - Telemetry consistency & frequency
        - Telemetry gap detection (dropped messages)
        - Data completeness (required fields present)
        - Event reporting (did robot report its own issues)
        """
        telemetry_data = db.query(Telemetry).filter(
            Telemetry.run_id == run_id
        ).order_by(Telemetry.timestamp).all()

        if not telemetry_data:
            return 0.0

        sub_scores = []

        # 1. Frequency score — enough telemetry reports? (30% weight)
        count = len(telemetry_data)
        if count >= 30:
            freq_score = 100.0
        elif count >= 15:
            freq_score = 80.0
        elif count >= 5:
            freq_score = 60.0
        else:
            freq_score = 30.0
        sub_scores.append(('frequency', freq_score, 0.3))

        # 2. Gap detection — consistent reporting interval? (30% weight)
        if len(telemetry_data) >= 3:
            timestamps = [t.timestamp for t in telemetry_data]
            intervals = []
            for i in range(1, len(timestamps)):
                delta = (timestamps[i] - timestamps[i - 1]).total_seconds()
                intervals.append(delta)
            if intervals:
                avg_interval = sum(intervals) / len(intervals)
                # Count gaps that are 3x longer than average
                gap_count = sum(1 for i in intervals if i > avg_interval * 3)
                gap_ratio = gap_count / len(intervals)
                gap_score = max(0, 100 - (gap_ratio * 200))
            else:
                gap_score = 50.0
        else:
            gap_score = 50.0
        sub_scores.append(('gaps', gap_score, 0.3))

        # 3. Data completeness — are required fields populated? (25% weight)
        complete_count = 0
        for t in telemetry_data:
            has_position = t.position is not None
            has_velocity = t.velocity is not None
            has_sensors = t.sensors is not None and len(t.sensors) > 0
            has_decision = t.decision is not None
            fields_present = sum([has_position, has_velocity, has_sensors, has_decision])
            if fields_present >= 3:
                complete_count += 1
        completeness_score = (complete_count / len(telemetry_data)) * 100
        sub_scores.append(('completeness', completeness_score, 0.25))

        # 4. Event reporting — did robot report events? (15% weight)
        event_count = db.query(func.count(Event.id)).filter(
            Event.run_id == run_id
        ).scalar()
        # Having some events shows the robot is self-aware enough to report them
        if event_count > 0:
            event_score = min(100, 60 + event_count * 10)
        else:
            # No events could mean nothing happened OR robot failed to report
            event_score = 70.0  # Give moderate credit
        sub_scores.append(('events', event_score, 0.15))

        communication_score = sum(score * weight for _, score, weight in sub_scores)
        logger.info(f"Communication score for run {run_id}: {communication_score:.2f}")
        return min(100.0, max(0.0, communication_score))

    async def calculate_overall_score(
        self,
        run_id: UUID,
        db: Session
    ) -> Dict[str, float]:
        """
        Calculate overall autonomy trust score

        Returns:
            Dict with all scores
        """
        # Calculate individual scores
        safety = await self.calculate_safety_score(run_id, db)
        recovery = await self.calculate_recovery_score(run_id, db)
        efficiency = await self.calculate_efficiency_score(run_id, db)
        communication = await self.calculate_communication_score(run_id, db)

        # Calculate weighted overall score
        overall = (
            self.weights["safety"] * safety +
            self.weights["recovery"] * recovery +
            self.weights["efficiency"] * efficiency +
            self.weights["communication"] * communication
        )

        scores = {
            "safety_score": round(safety, 2),
            "recovery_score": round(recovery, 2),
            "efficiency_score": round(efficiency, 2),
            "communication_score": round(communication, 2),
            "overall_score": round(overall, 2)
        }

        logger.info(f"Overall score for run {run_id}: {overall:.2f}")
        return scores

    def generate_recommendation(self, overall_score: float) -> str:
        """
        Generate deployment recommendation based on score
        """
        if overall_score >= 90:
            return "READY - Approved for deployment"
        elif overall_score >= 70:
            return "CAUTION - Deploy with monitoring"
        elif overall_score >= 50:
            return "NOT READY - Further testing required"
        else:
            return "UNSAFE - Major issues detected"

    async def score_run(
        self,
        run_id: UUID,
        db: Session,
        broadcast: bool = True
    ) -> Score:
        """
        Score a simulation run and save results

        Args:
            run_id: Run to score
            db: Database session
            broadcast: Whether to broadcast score update

        Returns:
            Score object
        """
        # Calculate scores
        scores = await self.calculate_overall_score(run_id, db)

        # Generate recommendation
        recommendation = self.generate_recommendation(scores["overall_score"])
        scores["recommendation"] = recommendation

        # Save to database
        score = Score(
            run_id=run_id,
            **scores
        )
        db.add(score)
        db.commit()
        db.refresh(score)

        # Update run with trust score
        run = db.query(Run).filter(Run.id == run_id).first()
        if run:
            run.trust_score = scores["overall_score"]
            run.recommendation = recommendation
            db.commit()

        # Broadcast to dashboards
        if broadcast:
            await manager.broadcast_score_update(run_id, scores)

        logger.info(f"Scored run {run_id}: {scores['overall_score']:.2f} - {recommendation}")
        return score


# Global scoring engine instance
scoring_engine = ScoringEngine()
