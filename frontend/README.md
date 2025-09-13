# Fair Maps React Frontend

A modern, responsive React frontend for the Fair Maps disaster response system with AI fairness auditing.

## Features

- **Interactive Dashboard** - Real-time disaster monitoring with charts and metrics
- **Interactive Maps** - Leaflet.js integration for disaster visualization
- **Fairness Auditing** - Comprehensive AI bias monitoring and reporting
- **Data Management** - Monitor and manage multiple data sources
- **Model Training** - Visual model training interface with real-time progress
- **Settings Panel** - Comprehensive system configuration
- **Responsive Design** - Mobile-friendly with Tailwind CSS
- **Real-time Updates** - Live data streaming and notifications

## Technology Stack

- **Frontend Framework**: React 18
- **Styling**: Tailwind CSS with custom design system
- **State Management**: Context API with useReducer
- **Routing**: React Router DOM
- **Maps**: React Leaflet with OpenStreetMap
- **Charts**: Recharts for data visualization
- **Icons**: Heroicons
- **HTTP Client**: Axios
- **Animations**: Framer Motion
- **UI Components**: Headless UI

## Project Structure

```
frontend/
├── public/                 # Static assets
├── src/
│   ├── components/        # Reusable components
│   │   ├── Common/       # Common UI components
│   │   └── Layout/       # Layout components
│   ├── contexts/         # React Context providers
│   ├── pages/            # Page components
│   ├── App.js            # Main app component
│   ├── index.js          # Entry point
│   └── index.css         # Global styles
├── package.json          # Dependencies
└── tailwind.config.js    # Tailwind configuration
```

## Getting Started

### Prerequisites

- Node.js 16+ and npm
- Backend API running on http://localhost:8000

### Installation

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Create environment file:
```bash
cp .env.example .env
```

4. Configure environment variables in `.env`:
```
REACT_APP_API_URL=http://localhost:8000
REACT_APP_MAPBOX_TOKEN=your_mapbox_token_here
```

5. Start the development server:
```bash
npm start
```

The application will open at http://localhost:3000

## Available Scripts

- `npm start` - Start development server
- `npm build` - Build for production
- `npm test` - Run tests
- `npm run eject` - Eject from Create React App

## Key Components

### Dashboard
- Real-time disaster metrics
- Interactive charts and visualizations
- System health monitoring
- Recent alerts and notifications

### Interactive Map
- Leaflet.js integration
- Disaster markers with risk levels
- Real-time data overlay
- Search and filtering capabilities
- Popup details with AI predictions

### Fairness Audit
- AI bias detection and monitoring
- Radar charts for fairness metrics
- Historical trend analysis
- Bias alerts and recommendations
- Geographic and demographic analysis

### Data Sources
- Monitor multiple data streams
- Real-time status indicators
- Data refresh capabilities
- Source configuration management

### Model Training
- Visual training interface
- Real-time progress tracking
- Performance metrics
- Training logs and history

## Design System

### Colors
- **Primary**: Blue palette for main actions
- **Success**: Green for positive states
- **Warning**: Yellow/orange for cautions
- **Danger**: Red for errors and high risk
- **Neutral**: Gray scale for content

### Typography
- **Font**: Inter (Google Fonts)
- **Sizes**: Responsive scaling with Tailwind
- **Weights**: 300-700 range

### Components
- **Cards**: Consistent shadow and border radius
- **Buttons**: Multiple variants with hover states
- **Forms**: Consistent input styling
- **Navigation**: Clean sidebar with active states

## State Management

The application uses React Context with useReducer for state management:

```javascript
// State structure
{
  disasters: [],           // Disaster data
  predictions: [],         // AI predictions
  fairnessMetrics: {},     // Fairness audit results
  dataSources: [],         // Data source status
  mapCenter: [0, 0],       // Map position
  selectedDisaster: null,  // Selected disaster
  loading: false,          // Loading state
  error: null,             // Error messages
  notifications: []        // UI notifications
}
```

## API Integration

The frontend communicates with the FastAPI backend using Axios:

- **Base URL**: Configurable via environment variables
- **Timeout**: 10 seconds default
- **Error Handling**: Automatic error notifications
- **Retry Logic**: Built-in retry for failed requests

## Responsive Design

The interface is fully responsive using Tailwind CSS:

- **Mobile**: Single column layout, collapsible sidebar
- **Tablet**: Adjusted grid layouts, touch-friendly controls
- **Desktop**: Full multi-column layout, hover effects

## Real-time Features

- **Live Data Updates**: Automatic refresh of disaster data
- **Notifications**: Toast notifications for alerts
- **Progress Tracking**: Real-time training progress
- **Status Indicators**: Live system health monitoring

## Accessibility

- **Keyboard Navigation**: Full keyboard support
- **Screen Readers**: ARIA labels and semantic HTML
- **Color Contrast**: WCAG compliant color combinations
- **Focus Management**: Clear focus indicators

## Performance

- **Code Splitting**: Lazy loading of routes
- **Image Optimization**: Responsive images
- **Bundle Size**: Optimized dependencies
- **Caching**: API response caching

## Deployment

### Production Build

```bash
npm run build
```

### Environment Variables

Set the following environment variables for production:

```
REACT_APP_API_URL=https://your-api-domain.com
REACT_APP_MAPBOX_TOKEN=your_production_mapbox_token
```

### Docker Deployment

The application includes Docker configuration for containerized deployment.

## Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## Contributing

1. Follow the existing code style
2. Use TypeScript for new components (optional)
3. Add tests for new features
4. Update documentation
5. Ensure responsive design

## License

This project is part of the Fair Maps disaster response system.
