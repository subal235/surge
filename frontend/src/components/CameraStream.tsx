'use client';

import { Video, VideoOff } from 'lucide-react';
import type { CameraData } from '@/types';

interface CameraStreamProps {
  camera?: CameraData;
}

export function CameraStream({ camera }: CameraStreamProps) {
  const hasStream = camera?.data;

  return (
    <div className="glass rounded-[24px] p-6 border-white/[0.02]">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Video className="w-5 h-5 text-primary" />
          <h3 className="text-lg font-black text-white tracking-widest font-display uppercase">Camera Feed</h3>
        </div>
        {camera && (
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
            <span className="text-[10px] text-slate-600 font-black uppercase">Live</span>
          </div>
        )}
      </div>

      <div className="relative aspect-video bg-black/50 rounded-xl overflow-hidden border border-white/[0.05]">
        {hasStream ? (
          <>
            <img
              src={`data:image/${camera.format || 'jpeg'};base64,${camera.data}`}
              alt="Drone camera view"
              className="w-full h-full object-cover"
            />

            {/* Overlay Info */}
            <div className="absolute top-3 left-3 right-3 flex items-start justify-between pointer-events-none">
              <div className="glass rounded-lg px-3 py-1.5 border border-white/[0.1]">
                <span className="text-[10px] text-white font-mono font-bold">
                  {camera.width}x{camera.height} • {camera.quality || 100}% quality
                </span>
              </div>
              {camera.detected_objects && camera.detected_objects.length > 0 && (
                <div className="glass rounded-lg px-3 py-1.5 border border-green-500/[0.3] bg-green-500/[0.1]">
                  <span className="text-[10px] text-green-400 font-bold uppercase">
                    {camera.detected_objects.length} Objects Detected
                  </span>
                </div>
              )}
            </div>

            {/* Detection Overlays */}
            {camera.detected_objects && camera.detected_objects.map((obj: any, idx: number) => (
              <div
                key={idx}
                className="absolute border-2 border-green-500 rounded"
                style={{
                  left: `${obj.x * 100}%`,
                  top: `${obj.y * 100}%`,
                  width: `${obj.width * 100}%`,
                  height: `${obj.height * 100}%`,
                }}
              >
                <span className="absolute -top-6 left-0 bg-green-500 text-black text-[10px] font-bold px-2 py-0.5 rounded">
                  {obj.label} {obj.confidence ? `${(obj.confidence * 100).toFixed(0)}%` : ''}
                </span>
              </div>
            ))}
          </>
        ) : (
          <div className="w-full h-full flex flex-col items-center justify-center">
            <VideoOff className="w-12 h-12 text-slate-700 mb-3" />
            <p className="text-slate-600 font-bold">No camera feed</p>
            <p className="text-sm text-slate-700 mt-1">Waiting for video stream...</p>
          </div>
        )}
      </div>

      {/* Camera Stats */}
      {camera && (
        <div className="mt-4 grid grid-cols-3 gap-3">
          <div className="glass rounded-lg p-3 border-white/[0.02]">
            <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest block mb-1">
              Resolution
            </span>
            <span className="text-sm font-black text-white font-mono">
              {camera.width}x{camera.height}
            </span>
          </div>
          <div className="glass rounded-lg p-3 border-white/[0.02]">
            <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest block mb-1">
              Format
            </span>
            <span className="text-sm font-black text-white uppercase">
              {camera.format || 'JPEG'}
            </span>
          </div>
          <div className="glass rounded-lg p-3 border-white/[0.02]">
            <span className="text-[10px] text-slate-600 font-black uppercase tracking-widest block mb-1">
              Quality
            </span>
            <span className="text-sm font-black text-white">
              {camera.quality || 100}%
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
