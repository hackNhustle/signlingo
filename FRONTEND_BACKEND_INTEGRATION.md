# 🤟 SignLingo - ISL Learning Platform

## 🚀 Complete Frontend ↔ Backend Integration

### 📋 Project Structure
```
thadomal-coll/
├── backend/                 # Flask API Server
│   ├── app.py              # Main Flask application
│   ├── models.py           # Database models
│   ├── requirements.txt    # Python dependencies
│   └── .env               # Environment variables
├── frontend/               # React + Vite Application
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── services/       # API integration
│   │   └── ...
│   ├── package.json       # Node dependencies
│   └── vite.config.js     # Vite configuration
├── AiModel/               # AI/ML Models
└── start-servers.bat      # Quick startup script
```

## 🔧 Setup Instructions

### 1. Backend Setup (Flask)
```bash
cd backend
pip install -r requirements.txt
python app.py
```
**Backend runs on:** http://localhost:5002

### 2. Frontend Setup (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
**Frontend runs on:** http://localhost:3000

### 3. Quick Start (Both Servers)
```bash
# Double-click or run:
start-servers.bat
```

## 🌐 API Integration Features

### ✅ Complete API Service (`frontend/src/services/api.js`)
- **Authentication APIs**: Login, Register, Profile
- **ISL Conversion APIs**: Text-to-Sign, Sign-to-Text, Speech-to-Sign
- **Learning APIs**: Alphabet, Vocabulary, STEM modules
- **Practice APIs**: Progress tracking, Analytics
- **System APIs**: Health check, Feedback

### ✅ Enhanced Components

#### 1. **Translator Component** (`/translate`)
- ✅ Backend integration for text-to-sign conversion
- ✅ Real-time speech recognition
- ✅ 3D Avatar animations
- ✅ Error handling and fallbacks
- ✅ Processing status indicators

#### 2. **SignToWord Component** (`/sign-to-word`)
- ✅ Real-time camera capture
- ✅ Backend sign recognition API
- ✅ Auto-detection mode
- ✅ Manual capture option
- ✅ Confidence scoring
- ✅ Detection history

#### 3. **Login/Signup Components**
- ✅ JWT token authentication
- ✅ Secure API communication
- ✅ Error handling
- ✅ Auto-redirect on success

## 🔗 API Endpoints

### Authentication
- `POST /auth/register` - User registration
- `POST /auth/login` - User login
- `GET /auth/role` - Get user role
- `GET /user/profile` - Get user profile

### ISL Conversion (Core Features)
- `POST /convert/text-to-sign` - Convert text to ISL
- `POST /convert/sign-to-text` - Convert ISL to text
- `POST /convert/speech-to-sign` - Convert speech to ISL

### Learning & Practice
- `GET /alphabet/list` - Get alphabet list
- `GET /vocabulary/{letter}` - Get vocabulary by letter
- `GET /stem/modules` - Get STEM learning modules
- `POST /practice/submit` - Submit practice session

### System & Utilities
- `GET /health` - Health check
- `GET /test` - Test connection
- `POST /feedback` - Submit feedback

## 🧪 Testing the Integration

### 1. Connection Test Page
Visit: http://localhost:3000/test-connection

This page automatically tests:
- ✅ Backend server connectivity
- ✅ Database connection
- ✅ Authentication status
- ✅ API endpoints functionality
- ✅ Error handling

### 2. Manual Testing Steps

1. **Start both servers**
   ```bash
   # Backend
   cd backend && python app.py
   
   # Frontend  
   cd frontend && npm run dev
   ```

2. **Test Authentication**
   - Go to `/login`
   - Register new user or login
   - Check if token is stored

3. **Test ISL Conversion**
   - Go to `/translate`
   - Type text or use microphone
   - Check backend API calls in Network tab
   - Verify avatar animations

4. **Test Sign Recognition**
   - Go to `/sign-to-word`
   - Allow camera access
   - Test manual capture and auto-detection
   - Check API responses

## 🔧 Configuration

### Frontend Configuration (`vite.config.js`)
```javascript
server: {
  port: 3000,
  proxy: {
    '/api': 'http://localhost:5002',
    '/auth': 'http://localhost:5002',
    '/convert': 'http://localhost:5002'
  }
}
```

### Backend Configuration (`app.py`)
```python
app.run(debug=True, port=5002, host='0.0.0.0')
CORS(app)  # Enables cross-origin requests
```

## 🚨 Troubleshooting

### Common Issues & Solutions

1. **CORS Errors**
   - ✅ Fixed: CORS enabled in Flask backend
   - ✅ Fixed: Proxy configured in Vite

2. **API Connection Failed**
   - Check if backend is running on port 5002
   - Check if frontend is running on port 3000
   - Use connection test page: `/test-connection`

3. **Authentication Issues**
   - Clear localStorage: `localStorage.clear()`
   - Check JWT token in Network tab
   - Verify backend auth endpoints

4. **Camera/Microphone Not Working**
   - Use HTTPS or localhost
   - Check browser permissions
   - Test in Chrome/Firefox

## 📱 Features Working

### ✅ Fully Integrated Features
- 🔐 **User Authentication** (Login/Register)
- 🗣️ **Text-to-Sign Translation** with 3D Avatar
- 📷 **Sign-to-Text Recognition** with Camera
- 🎤 **Speech-to-Sign Conversion**
- 📊 **Real-time API Communication**
- 🔄 **Error Handling & Fallbacks**
- 📈 **Connection Status Monitoring**

### 🔄 API Communication Flow
```
Frontend (React) ↔ Vite Proxy ↔ Flask Backend ↔ MongoDB ↔ AI Model
```

## 🌟 Key Integration Points

1. **API Service Layer**: Centralized API calls with error handling
2. **JWT Authentication**: Secure token-based auth
3. **Real-time Processing**: Live camera/microphone integration
4. **3D Avatar Integration**: Backend-driven animations
5. **Proxy Configuration**: Seamless dev environment
6. **Error Boundaries**: Graceful error handling
7. **Connection Testing**: Built-in diagnostics

## 🚀 Next Steps

1. **Deploy to Production**
   - Configure production API URLs
   - Set up environment variables
   - Deploy backend to cloud service
   - Deploy frontend to Vercel/Netlify

2. **Add More Features**
   - Real-time collaboration
   - Advanced analytics
   - Mobile app integration
   - Offline mode

## 📞 Support

If you encounter any issues:
1. Check the connection test page: `/test-connection`
2. Verify both servers are running
3. Check browser console for errors
4. Review API responses in Network tab

---

**🎉 Your frontend and backend are now fully connected and working together!**

**Quick Start:** Run `start-servers.bat` and visit http://localhost:3000