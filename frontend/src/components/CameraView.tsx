'use client';

import { useEffect, useRef } from 'react';
import { Video } from 'lucide-react';

interface CameraViewProps {
  cameraData?: {
    width?: number;
    height?: number;
    format?: string;
    data?: string;
    quality?: number;
  } | null;
  robotId?: string;
}

export function CameraView({ cameraData, robotId }: CameraViewProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    if (!cameraData?.data || !canvasRef.current) return;

    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const format = cameraData.format?.toUpperCase();

    if (format === 'JPEG' || format === 'PNG') {
      const img = new Image();
      img.onload = () => {
        canvas.width = img.width;
        canvas.height = img.height;
        ctx.drawImage(img, 0, 0);
      };
      img.onerror = () => console.error('Failed to decode camera image');
      const mime = format === 'PNG' ? 'image/png' : 'image/jpeg';
      img.src = `data:${mime};base64,${cameraData.data}`;
    } else {
      try {
        const imageData = atob(cameraData.data);
        const bytes = new Uint8ClampedArray(imageData.length);
        for (let i = 0; i < imageData.length; i++) {
          bytes[i] = imageData.charCodeAt(i);
        }
        const width = cameraData.width || 320;
        const height = cameraData.height || 240;
        const imgData = new ImageData(width, height);
        for (let i = 0; i < Math.min(bytes.length, imgData.data.length); i++) {
          imgData.data[i] = bytes[i];
        }
        ctx.putImageData(imgData, 0, 0);
      } catch (error) {
        console.error('Camera view error:', error);
      }
    }
  }, [cameraData]);

  const hasCamera = cameraData?.data;

  return (
    <div className="w-full">
      <div className="relative bg-[#070b14] rounded-2xl overflow-hidden border border-white/[0.05] shadow-2xl group">
        {hasCamera ? (
          <>
            <canvas
              ref={canvasRef}
              width={cameraData?.width || 320}
              height={cameraData?.height || 240}
              className="w-full h-auto opacity-90 group-hover:opacity-100 transition-opacity"
              style={{ imageRendering: 'pixelated' }}
            />
            {/* Scanline Effect Overlay */}
            <div className="absolute inset-0 pointer-events-none bg-[linear-gradient(rgba(18,16,16,0)_50%,rgba(0,0,0,0.1)_50%),linear-gradient(90deg,rgba(255,0,0,0.03),rgba(0,255,0,0.01),rgba(0,0,255,0.03))] bg-[length:100%_4px,3px_100%]" />

            {/* Overlay info */}
            <div className="absolute bottom-4 left-4 flex flex-col gap-1">
              <div className="bg-black/80 backdrop-blur-md px-3 py-1 rounded-lg border border-white/10 text-[9px] text-primary-bright font-mono font-bold tracking-wider">
                CAM_INPUT_01 // {cameraData?.width}x{cameraData?.height} {cameraData?.format || 'RGB'}
              </div>
            </div>

            <div className="absolute top-4 right-4 flex items-center gap-2 bg-red-500/20 backdrop-blur-md border border-red-500/40 px-3 py-1 rounded-lg text-[9px] font-black text-red-500 tracking-[0.1em]">
              <div className="w-2 h-2 bg-red-500 rounded-full animate-pulse shadow-[0_0_8px_rgba(239,68,68,0.8)]" />
              LIVE DATA STREAM
            </div>

            <div className="absolute top-4 left-4 text-[9px] font-mono text-white/30 tracking-widest uppercase">
              Encrypted Segment 0x4f2b
            </div>
          </>
        ) : (
          <div className="flex items-center justify-center h-56 text-slate-600">
            <div className="text-center group">
              <div className="relative w-12 h-12 mx-auto mb-4">
                <div className="absolute inset-0 border border-primary/20 rounded-xl animate-ping opacity-20" />
                <Video className="w-full h-full opacity-20 group-hover:opacity-40 transition-opacity relative z-10" />
              </div>
              <p className="text-[10px] font-bold text-slate-500 uppercase tracking-[0.2em] font-display">No Camera Link</p>
              <p className="text-[9px] text-slate-700 mt-1 uppercase tracking-wider">Awaiting Command Initiation</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
