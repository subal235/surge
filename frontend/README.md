# Surge Dashboard

Real-time dashboard for the Surge Autonomy Validation Platform.

## Features

- **Live Telemetry** - Real-time robot position, battery, sensors
- **Trust Score Display** - Autonomy scoring visualization
- **Event Monitoring** - Live stress events and failures
- **Stress Controls** - Inject failures with one click
- **Run Management** - Create and monitor simulation runs
- **WebSocket Updates** - Sub-100ms latency

## Tech Stack

- **Next.js 14** - React framework
- **TypeScript** - Type safety
- **Tailwind CSS** - Styling
- **Recharts** - Data visualization
- **WebSockets** - Real-time updates

## Quick Start

### Development

```bash
# Install dependencies
npm install

# Copy environment variables
cp .env.example .env.local

# Start development server
npm run dev
```

Dashboard will be available at `http://localhost:3000`

### Production (Vercel)

1. **Connect to GitHub**
   - Push code to GitHub repository

2. **Deploy to Vercel**
   ```bash
   npm install -g vercel
   vercel
   ```

3. **Configure Environment Variables** in Vercel dashboard:
   - `NEXT_PUBLIC_BACKEND_URL` - Your Vultr backend URL
   - `NEXT_PUBLIC_WS_URL` - WebSocket URL (wss://)

4. **Deploy**
   ```bash
   vercel --prod
   ```

## Environment Variables

```env
# Local Development
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000

# Production (Vercel)
NEXT_PUBLIC_BACKEND_URL=https://your-backend.vultr.com
NEXT_PUBLIC_WS_URL=wss://your-backend.vultr.com
```

## Project Structure

```
frontend/
├── src/
│   ├── app/
│   │   ├── layout.tsx      # Root layout
│   │   ├── page.tsx        # Main dashboard
│   │   └── globals.css     # Global styles
│   ├── components/         # React components
│   ├── lib/
│   │   ├── api.ts          # API client
│   │   └── useWebSocket.ts # WebSocket hook
│   └── types/
│       └── index.ts        # TypeScript types
├── public/                 # Static assets
├── package.json
├── tailwind.config.ts
├── tsconfig.json
└── vercel.json
```

## Dashboard Features

### Live Telemetry

Real-time display of:
- Robot position (X, Y, Z)
- Battery level with visual indicator
- Current task
- Last decision + confidence

### Trust Score

Displays:
- Overall autonomy score (0-100)
- Safety score
- Recovery score
- Efficiency score
- Communication score
- Deployment recommendation

### Events Log

Shows recent events:
- Stress injections
- Failures
- Recoveries
- Severity levels

### Stress Testing Controls

One-click buttons to inject:
- **Sensor Noise** - Degrade sensor quality
- **Communication Delay** - Add latency
- **Battery Drain** - Accelerate battery drain
- **Task Conflict** - Send conflicting tasks
- **Random Failure** - Surprise the robot

## WebSocket Integration

Dashboard connects to backend via WebSocket:

```typescript
// Automatic reconnection
const { connected, lastMessage } = useWebSocket((message) => {
  switch (message.type) {
    case 'telemetry':
      // Update robot state
      break;
    case 'event':
      // Show event
      break;
    case 'score_update':
      // Update trust score
      break;
  }
});
```

Messages received:
```json
{
  "type": "telemetry",
  "run_id": "uuid",
  "payload": {
    "position": {"x": 10.5, "y": 3.2, "z": 0},
    "battery": 85.3,
    "decision": "navigate_to_target",
    "confidence": 0.92
  }
}
```

## API Integration

REST API calls:

```typescript
// Create new run
const run = await createRun('robot_001');

// Get run details
const details = await fetchRun(run.id);

// Inject stress
await injectStress({
  run_id: run.id,
  stress_type: 'sensor_noise',
  severity: 'high'
});

// Get score
const score = await fetchRunScore(run.id);
```

## Customization

### Add New Pages

Create new files in `src/app/`:
```typescript
// src/app/reports/page.tsx
export default function Reports() {
  return <div>Reports Page</div>;
}
```

### Add Components

Create reusable components in `src/components/`:
```typescript
// src/components/MetricCard.tsx
export function MetricCard({ title, value }: Props) {
  return (
    <div className="bg-white p-6 rounded-lg shadow">
      <h3>{title}</h3>
      <p>{value}</p>
    </div>
  );
}
```

### Styling

Tailwind CSS classes:
```tsx
<div className="bg-blue-600 text-white p-4 rounded-lg shadow-lg">
  Custom styled component
</div>
```

## Performance

- **WebSocket Auto-Reconnect** - Reconnects after 3s if disconnected
- **Optimized Renders** - React memo and callbacks
- **Lazy Loading** - Code splitting with Next.js
- **CDN Delivery** - Vercel global CDN

## Troubleshooting

**Dashboard shows "Disconnected":**
- Check backend is running
- Verify WebSocket URL in `.env.local`
- Check CORS settings in backend

**No telemetry appearing:**
- Verify robot is connected to backend
- Check run ID matches
- Open browser console for errors

**Vercel deployment fails:**
- Check build logs in Vercel dashboard
- Verify environment variables are set
- Ensure `npm run build` works locally

## Development Tips

**Hot Reload:**
```bash
npm run dev
# Edit files and see changes instantly
```

**Type Checking:**
```bash
npx tsc --noEmit
```

**Linting:**
```bash
npm run lint
```

**Build for Production:**
```bash
npm run build
npm start
```

## Deployment Checklist

- [ ] Push code to GitHub
- [ ] Connect repository to Vercel
- [ ] Set environment variables in Vercel
- [ ] Configure custom domain (optional)
- [ ] Deploy to production
- [ ] Test WebSocket connection
- [ ] Verify API calls work

## Future Enhancements

- [ ] Historical run comparison
- [ ] Video recording playback
- [ ] Custom scenario editor
- [ ] Multi-robot dashboard
- [ ] Export reports as PDF
- [ ] Dark mode
- [ ] Mobile responsive design

## License

MIT
