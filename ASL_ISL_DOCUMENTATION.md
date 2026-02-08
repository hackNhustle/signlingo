# ASL & ISL Sign Language System

## Overview
Your application now supports both **American Sign Language (ASL)** and **Indian Sign Language (ISL)** with the ability to switch between them seamlessly.

## System Architecture

### Language Context
- **File**: `frontend/src/context/LanguageContext.jsx`
- Manages global language state (ISL/ASL)
- Provides `useLanguage()` hook for components to access current language

### Avatar Component
- **File**: `frontend/src/components/Avatar3D.jsx`
- Updated to use language-specific animations
- Automatically loads ISL or ASL animations based on language context

### Language Toggle UI
- **File**: `frontend/src/components/LanguageToggle.jsx`
- Simple toggle button to switch between ISL and ASL
- Shows current language selection

---

## Common ASL Signs Implemented

### Basic Greetings
1. **HELLO** - Wave hand to side (friendly greeting)
2. **GOODBYE** - Wave hand downward (farewell)

### Courtesy Words
3. **THANKYOU** - Fingertips touch lips and move forward (gratitude)
4. **PLEASE** - Hand on chest in circular motion (polite request)

### Yes/No Responses
5. **YES** - Fist nods up and down (affirmation)
6. **NO** - Hand shake left and right (negation)

### Emotions & Actions
7. **LOVE** - Cross arms over heart (deep affection)
8. **HELP** - One hand supporting the other (assistance)

### Common Nouns
9. **WATER** - W handshape moving down (liquid/drink)
10. **FOOD** - Fingertips together at mouth moving down (eating/meal)

---

## Common ISL Signs (Existing)

The system already includes ISL animations for:
- Letters (A-Z)
- Numbers (0-9)
- Common words (TIME, HOME, PERSON, YOU, SLEEP, HELLO, etc.)

**Location**: `frontend/src/Animations/`

---

## How It Works

### Language Switching Flow
```
User clicks Language Toggle
    ↓
LanguageContext updates (ISL/ASL)
    ↓
Avatar3D component receives language change
    ↓
Next animation uses the selected language's library
    ↓
Avatar performs ISL or ASL gesture
```

### Text-to-Sign Process
1. User enters text (via voice or typing)
2. Component checks `useLanguage()` for current language
3. Looks up animation in appropriate library:
   - ISL: `Animations/words/`, `Animations/alphabets/`
   - ASL: `Animations/ASL/Words/`, `Animations/ASL/Alphabets/`
4. If word exists → play word animation
5. If not → spell letter by letter

---

## Adding New Signs

### To add a new ASL word:

1. Create file: `frontend/src/Animations/ASL/Words/YOURWORD.js`
2. Define animations:
```javascript
export const YOURWORD = (ref) => {
    let animations = [];
    
    // Define bone rotations
    animations.push(["mixamorigRightArm", "rotation", "x", Math.PI/4, "+"]);
    // ... more animations
    
    ref.animations.push(animations);
    
    if (ref.pending === false) {
        ref.pending = true;
        ref.animate();
    }
};
```

3. Update `frontend/src/Animations/ASL/Words/index.js`:
```javascript
import { YOURWORD } from './YOURWORD';
export { YOURWORD, /* ... other exports ... */ };
```

---

## Animation Structure

Each animation consists of:
- **Bone Name**: Which part of the skeleton to move (e.g., `mixamorigRightArm`)
- **Action**: Type of transformation (`rotation` or `position`)
- **Axis**: Which axis to animate (`x`, `y`, or `z`)
- **Limit**: Target value in radians or units
- **Direction**: `+` (add) or `-` (subtract) to reach the limit

**Common Bones**:
- `mixamorigRightArm` / `mixamorigLeftArm` - Upper arm
- `mixamorigRightForeArm` / `mixamorigLeftForeArm` - Forearm
- `mixamorigRightHand` / `mixamorigLeftHand` - Hand
- `mixamorigRightHandIndex1` - Fingers (Index, Middle, Ring, Pinky)

---

## Files Modified/Created

### New Files Created:
```
frontend/src/
├── context/
│   └── LanguageContext.jsx (NEW)
├── components/
│   ├── LanguageToggle.jsx (NEW)
│   └── Avatar3D.jsx (MODIFIED)
└── Animations/
    └── ASL/
        ├── Words/
        │   ├── HELLO.js
        │   ├── GOODBYE.js
        │   ├── THANKYOU.js
        │   ├── PLEASE.js
        │   ├── YES.js
        │   ├── NO.js
        │   ├── LOVE.js
        │   ├── HELP.js
        │   ├── WATER.js
        │   ├── FOOD.js
        │   └── index.js
        └── Alphabets/
            ├── A.js
            └── index.js
```

### Files Modified:
- `frontend/src/App.jsx` - Added LanguageProvider wrapper
- `frontend/src/components/Avatar3D.jsx` - Added language selection logic
- `frontend/src/components/Translator.tsx` - Added LanguageToggle component

---

## Usage Example

```jsx
import { useLanguage } from '../context/LanguageContext.jsx';
import Avatar3D from './Avatar3D.jsx';

function MyComponent() {
  const { language, switchLanguage } = useLanguage();
  const avatarRef = useRef(null);

  // Switch to ASL
  const handleASL = () => switchLanguage('ASL');
  
  // Switch to ISL
  const handleISL = () => switchLanguage('ISL');

  // Animate text in current language
  const handleSign = (text) => {
    if (avatarRef.current) {
      avatarRef.current.performSign(text);
    }
  };

  return (
    <div>
      <button onClick={handleASL}>Use ASL</button>
      <button onClick={handleISL}>Use ISL</button>
      <Avatar3D ref={avatarRef} />
      <input onSubmit={(e) => handleSign(e.target.value)} />
    </div>
  );
}
```

---

## Next Steps

### To expand the system:
1. **Add more ASL words** - Create animations for additional common signs
2. **Add ASL alphabets** - Complete all 26 letters (currently has A)
3. **Add numbers** - Create ASL number signs (1-10, etc.)
4. **Add more ISL words** - Expand ISL vocabulary
5. **Gesture recognition** - Add video-based sign recognition for both languages
6. **Performance optimization** - Cache loaded animations
7. **Animation tuning** - Adjust speeds and timings for naturalness

---

## Technical Notes

- Uses **Three.js** for 3D rendering
- GLTFLoader for loading 3D models (.glb format)
- Skeleton-based animation using bone rotations
- Context API for global language state management
- React hooks for clean component architecture

---

## Troubleshooting

**Sign not animating?**
- Check word exists in selected language's index.js
- Verify bone names are correct
- Ensure ref.animations.push() is called
- Check that ref.animate() is triggered

**Language not switching?**
- Verify LanguageProvider wraps your app
- Check useLanguage() hook is being called
- Ensure language state is being passed to Avatar3D

**Avatar not loading?**
- Check .glb model path is correct
- Verify Three.js is properly installed
- Check browser console for loading errors
