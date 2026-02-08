# 🚀 Dynamic Analytics Setup Guide

Your analytics system is now **fully dynamic** and will update automatically!

## 📋 Current Status

✅ Backend tracks all practice sessions automatically  
✅ Profile page displays real-time analytics  
✅ Data updates every time you practice  
⚠️ **You need to register/login first**

---

## 🔧 Setup Steps

### 1️⃣ Start Your Servers

**Terminal 1 - Backend:**
```bash
cd backend
python app.py
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

### 2️⃣ Register Your Account

1. Open the frontend (usually http://localhost:5173)
2. Click "Register" or "Sign Up"
3. Create your account with:
   - Username
   - Email
   - Password

### 3️⃣ Seed Initial Analytics Data (Optional)

After registering, populate your profile with 30 days of sample data:

```bash
cd backend
python seed_user_analytics.py
```

Or specify your user ID directly:
```bash
python seed_user_analytics.py 6980deab6ff6f53c17865d33
```

---

## 🎯 How Dynamic Analytics Works

### Automatic Tracking

Every time you practice, the system **automatically records**:

1. **Practice Sessions** (`/practice/submit` endpoint)
   - Session type (alphabet, vocabulary, writing, etc.)
   - Score and accuracy
   - Duration
   - Character/sign practiced
   - Timestamp

2. **Analytics Events** (various endpoints)
   - Videos watched
   - STEM lessons completed
   - Vocabulary learned
   - ISL conversions used

### Real-Time Display

Your **Profile Page** shows:

📊 **Stats Cards:**
- 🔥 Learning Streak (consecutive days of practice)
- 🎯 Signs Learned (unique signs practiced)
- 📈 Accuracy (average score from all sessions)
- 🏆 Achievements (auto-unlocked based on performance)

📈 **Weekly Chart:**
- Learning hours per day for the past 7 days
- Updates daily as you practice

📜 **Recent Activity:**
- Latest practice sessions with scores
- Chronological activity timeline

---

## 💾 Where Data is Stored

### MongoDB Collections:

1. **`practice_sessions`** - All your practice records
   ```json
   {
     "user_id": "your_id",
     "session_type": "alphabet_practice",
     "character": "A",
     "score": 95,
     "duration": 30,
     "created_at": "2026-02-02T10:30:00Z"
   }
   ```

2. **`analytics_events`** - Activity tracking
   ```json
   {
     "user_id": "your_id",
     "event_type": "vocabulary_learned",
     "event_data": {"character": "Hello", "score": 90},
     "created_at": "2026-02-02T10:30:00Z"
   }
   ```

---

## 🔄 Data Updates

### Automatic Updates:
- ✅ Every practice session → Instant update
- ✅ Every video watched → Activity logged
- ✅ Every lesson completed → Progress tracked
- ✅ Daily streak → Auto-calculated from consecutive days
- ✅ Achievements → Unlocked when criteria met

### No Manual Updates Needed!
The system handles everything automatically. Just use the app normally.

---

## 🧪 Testing Your Setup

### After Registration:

1. **Go to Profile Page** - Should show:
   - Your username
   - Default stats (0 streak, 0 signs if no practice yet)
   - Empty weekly chart (if no sessions)

2. **Run Seed Script** (optional for demo data):
   ```bash
   python seed_user_analytics.py
   ```
   
3. **Refresh Profile** - Should now show:
   - 30 days of practice history
   - Calculated streak (e.g., 7 days)
   - Multiple signs learned (e.g., 25 signs)
   - Average accuracy (75-98%)
   - Unlocked achievements

4. **Do Real Practice** - Use any practice feature:
   - Alphabet practice
   - Sign learning
   - Writing practice
   - Watch videos
   
5. **Check Profile Again** - New session appears immediately!

---

## 🎨 Profile Picture Upload

Your profile also has **dynamic profile picture upload**:

1. Click the camera icon on your profile picture
2. Select an image file (PNG, JPG, JPEG, GIF, WEBP)
3. Max size: 5MB
4. Picture updates instantly
5. Saved to database permanently

---

## 🐛 Troubleshooting

### "No users found"
→ Register an account first through the frontend

### "401 Unauthorized"
→ Login again, token may have expired

### "Profile shows 0 stats"
→ Either practice something OR run the seed script

### "Data not updating"
→ Check browser console (F12) for API errors
→ Verify backend is running on port 5002
→ Check MongoDB is running

---

## 📊 Sample Data vs Real Data

### With Seed Script:
- 30 days of practice sessions (sample)
- 50 analytics events (sample)
- Realistic scores (75-98%)
- Random practice gaps (realistic usage)

### Real Usage:
- Records ACTUAL practice sessions as you use the app
- ACTUAL scores you achieve
- ACTUAL time spent practicing
- TRUE learning streak based on consecutive days

**Both work together!** Seed data gives you a nice starting point, then your real practice data gets added on top.

---

## ✅ Summary

🎯 **Your User ID:** 6980deab6ff6f53c17865d33 (once you register)

📝 **Next Steps:**
1. Register your account
2. Run seed script for demo data (optional)
3. Start practicing - data updates automatically!
4. Check your profile to see real-time analytics

🚀 **The system is 100% dynamic** - no manual updates needed, everything happens automatically as you use the app!

---

**Need help?** Check the backend console for API logs or frontend console (F12) for errors.
