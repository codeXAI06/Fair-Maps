# Fair Maps Project - Manual Startup Guide

## Prerequisites
- Python 3.8+
- Node.js 16+
- Git Bash or Command Prompt

## 🚀 Starting the Project Manually

### Step 1: Backend Setup and Start

1. **Open a terminal/command prompt**
2. **Navigate to project directory:**
   ```bash
   cd "C:\Users\vijay\Desktop\Avinya\Demo project"
   ```

3. **Activate virtual environment:**
   ```bash
   source .venv/Scripts/activate
   ```
   
4. **Navigate to backend directory:**
   ```bash
   cd hackathon_api
   ```

5. **Start the backend server:**
   ```bash
   python main.py
   ```

6. **Verify backend is running:**
   - Server should start on `http://localhost:8000`
   - You should see: "INFO: Uvicorn running on http://0.0.0.0:8000"
   - Test API: Open `http://localhost:8000/api/disasters` in browser

### Step 2: Frontend Setup and Start

1. **Open a NEW terminal/command prompt** (keep backend running)
2. **Navigate to frontend directory:**
   ```bash
   cd "C:\Users\vijay\Desktop\Avinya\Demo project\frontend"
   ```

3. **Start the frontend development server:**
   ```bash
   npm start
   ```

4. **If port 3000 is busy:**
   - Choose "Y" when prompted to use another port
   - Or use: `npx serve -s build -l 3001` (if build exists)

5. **Access the application:**
   - Frontend will be available at `http://localhost:3000` (or another port)
   - The disaster map should load with real API data

## 🔧 Troubleshooting

### Backend Issues:
- **"ModuleNotFoundError"**: Make sure virtual environment is activated
- **Port 8000 busy**: Change port in `main.py` or kill existing process
- **Database errors**: Delete `.db` files and restart

### Frontend Issues:
- **Webpack dev server errors**: Try running on different port
- **API connection**: Ensure backend is running on port 8000
- **Module not found**: Run `npm install` first

### If Frontend Won't Start:
Alternative method using a simple HTTP server:
```bash
cd frontend
npm run build
npx serve -s build -l 3001
```

## 🌐 Application URLs

- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Frontend App**: http://localhost:3000 (or assigned port)
- **Disaster Map**: http://localhost:3000/disaster-map

## 🎯 Key Features to Test

1. **Real-time Disaster Data**: Map shows live disasters from weather APIs
2. **Interactive Map**: Click markers to see disaster details
3. **Filtering**: Use controls to filter by risk level and type
4. **API Integration**: Data updates every 5 minutes automatically

## 🔍 Verification Steps

1. ✅ Backend API responds at `/api/disasters`
2. ✅ Frontend loads without errors
3. ✅ Map displays with disaster markers
4. ✅ Clicking markers shows popup information
5. ✅ Filter controls work properly

---

**Note**: Keep both terminals open - one for backend, one for frontend.
The backend must be running before starting the frontend for proper API communication.
