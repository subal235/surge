'use client';

import { useEffect, useRef } from 'react';

interface RobotVisualizationProps {
  telemetry?: any;
  worldSize?: { width: number; height: number };
  obstacles?: { type: string; position: { x: number; y: number }; size: { width: number; height: number }; color: string }[];
}

export function RobotVisualization({ telemetry, worldSize = { width: 28, height: 22 }, obstacles = [] }: RobotVisualizationProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const W = canvas.width;
    const H = canvas.height;
    const scaleX = W / worldSize.width;
    const scaleY = H / worldSize.height;

    // Background
    ctx.fillStyle = '#070b14';
    ctx.fillRect(0, 0, W, H);

    // Subtle grid
    ctx.strokeStyle = 'rgba(59, 130, 246, 0.05)';
    ctx.lineWidth = 0.5;
    const gridStep = 4;
    for (let x = -worldSize.width / 2; x <= worldSize.width / 2; x += gridStep) {
      const px = (x + worldSize.width / 2) * scaleX;
      ctx.beginPath(); ctx.moveTo(px, 0); ctx.lineTo(px, H); ctx.stroke();
    }
    for (let y = -worldSize.height / 2; y <= worldSize.height / 2; y += gridStep) {
      const py = (y + worldSize.height / 2) * scaleY;
      ctx.beginPath(); ctx.moveTo(0, py); ctx.lineTo(W, py); ctx.stroke();
    }

    // Boundary
    ctx.strokeStyle = 'rgba(59, 130, 246, 0.1)';
    ctx.lineWidth = 2;
    ctx.strokeRect(1, 1, W - 2, H - 2);

    // Obstacles
    obstacles.forEach(obs => {
      const ox = (obs.position.x + worldSize.width / 2 - obs.size.width / 2) * scaleX;
      const oy = (obs.position.y + worldSize.height / 2 - obs.size.height / 2) * scaleY;
      const ow = obs.size.width * scaleX;
      const oh = obs.size.height * scaleY;

      ctx.fillStyle = obs.color + '20';
      ctx.strokeStyle = obs.color + '40';
      ctx.lineWidth = 1;
      ctx.fillRect(ox, oy, ow, oh);
      ctx.strokeRect(ox, oy, ow, oh);
    });

    // Robot
    if (telemetry?.position) {
      const rx = (telemetry.position.x + worldSize.width / 2) * scaleX;
      const ry = (telemetry.position.y + worldSize.height / 2) * scaleY;
      const trustScore = telemetry.trust_score ?? 75;
      const robotColor = trustScore >= 80 ? '#10b981' : trustScore >= 60 ? '#f59e0b' : '#ef4444';

      // Glow ring
      const gradient = ctx.createRadialGradient(rx, ry, 2, rx, ry, 24);
      gradient.addColorStop(0, robotColor + '30');
      gradient.addColorStop(1, robotColor + '00');
      ctx.fillStyle = gradient;
      ctx.beginPath(); ctx.arc(rx, ry, 24, 0, Math.PI * 2); ctx.fill();

      // Trust ring
      ctx.strokeStyle = robotColor + '40';
      ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(rx, ry, 12, 0, Math.PI * 2); ctx.stroke();

      ctx.strokeStyle = robotColor;
      ctx.lineWidth = 2.5;
      const startAngle = -Math.PI / 2;
      const endAngle = startAngle + (trustScore / 100) * Math.PI * 2;
      ctx.beginPath(); ctx.arc(rx, ry, 12, startAngle, endAngle); ctx.stroke();

      // Robot dot
      ctx.fillStyle = '#ffffff';
      ctx.shadowBlur = 10;
      ctx.shadowColor = robotColor;
      ctx.beginPath(); ctx.arc(rx, ry, 5, 0, Math.PI * 2); ctx.fill();
      ctx.shadowBlur = 0;

      // Direction arrow - Futuristic pointer
      if (telemetry.rotation) {
        const angle = telemetry.rotation.yaw || 0;
        const arrowLen = 20;
        const ax = rx + Math.cos(angle) * arrowLen;
        const ay = ry + Math.sin(angle) * arrowLen;

        ctx.strokeStyle = 'rgba(255,255,255,0.6)';
        ctx.lineWidth = 1;
        ctx.setLineDash([2, 2]);
        ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(ax, ay); ctx.stroke();
        ctx.setLineDash([]);

        ctx.fillStyle = robotColor;
        ctx.beginPath();
        const headLen = 6;
        const h1x = ax - headLen * Math.cos(angle - Math.PI / 6);
        const h1y = ay - headLen * Math.sin(angle - Math.PI / 6);
        const h2x = ax - headLen * Math.cos(angle + Math.PI / 6);
        const h2y = ay - headLen * Math.sin(angle + Math.PI / 6);
        ctx.moveTo(ax, ay); ctx.lineTo(h1x, h1y); ctx.lineTo(h2x, h2y); ctx.closePath(); ctx.fill();
      }

      // Score label
      ctx.fillStyle = '#ffffff';
      ctx.font = '900 10px Outfit, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(trustScore.toFixed(0), rx, ry - 20);
    }

    // "No data" state
    if (!telemetry?.position) {
      ctx.fillStyle = 'rgba(71, 85, 105, 0.4)';
      ctx.font = 'bold 11px Outfit, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('AWAITING TELEMETRY SIGNAL...', W / 2, H / 2);
    }
  }, [telemetry, worldSize, obstacles]);

  return (
    <canvas
      ref={canvasRef}
      width={480}
      height={360}
      className="w-full h-auto rounded-lg"
    />
  );
}
