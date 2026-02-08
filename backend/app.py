from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_restx import Api, Resource, fields
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from pymongo import MongoClient
import os
from dotenv import load_dotenv
import jwt
from datetime import datetime, timedelta
from functools import wraps
from models import User, Role, Video, PracticeSession, AnalyticsEvent
from bson import ObjectId
import base64
import cloudinary
import cloudinary.uploader

load_dotenv()

# Configure Cloudinary
cloudinary.config(
    cloud_name=os.getenv('CLOUDINARY_CLOUD_NAME', 'donbtthvf'),
    api_key=os.getenv('CLOUDINARY_API_KEY', '788746597461992'),
    api_secret=os.getenv('CLOUDINARY_API_SECRET', '5JNheSh-W_dytkxmeBRICisTSNE')
)

app = Flask(__name__)
cors_origins = [
    origin.strip()
    for origin in os.getenv('CORS_ALLOWED_ORIGINS', '').split(',')
    if origin.strip()
]
CORS(
    app,
    resources={r"/*": {"origins": cors_origins or "*"}},
    supports_credentials=True,
    allow_headers=["Content-Type", "Authorization"],
)
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'fallback_secret_key')
app.config['UPLOAD_FOLDER'] = os.path.join(os.getcwd(), 'uploads', 'profile_pics')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max file size
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Swagger API Documentation
api = Api(
    app,
    version='1.0',
    title='ISL Learning Platform API',
    description='Complete API documentation for Indian Sign Language Learning Platform',
    doc='/docs/',
    authorizations={
        'Bearer': {
            'type': 'apiKey',
            'in': 'header',
            'name': 'Authorization',
            'description': 'JWT token. Format: Bearer <your_jwt_token>'
        }
    }
)

# Create namespaces
auth_ns = api.namespace('auth', description='Authentication operations')
user_ns = api.namespace('user', description='User operations')
video_ns = api.namespace('videos', description='Video operations')
convert_ns = api.namespace('convert', description='ISL Conversion operations')

# MongoDB setup
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
client = MongoClient(MONGO_URI)
db = client['thadomal_db']

# Collections
users_collection = db['users']
roles_collection = db['roles']
videos_collection = db['videos']
practice_sessions_collection = db['practice_sessions']
analytics_events_collection = db['analytics_events']
glyphs_collection = db['glyphs']
alphabet_collection = db['alphabet']
vocabulary_collection = db['vocabulary']
sentences_collection = db['sentences']
stem_modules_collection = db['stem_modules']
stem_lessons_collection = db['stem_lessons']
stem_questions_collection = db['stem_questions']
feedback_collection = db['feedback']

# JWT Token decorator
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'error': 'Token missing'}), 401
        
        try:
            if token.startswith('Bearer '):
                token = token[7:]
            data = jwt.decode(token, app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
            
            # Convert user_id to ObjectId for MongoDB query
            try:
                user_id = ObjectId(data['user_id'])
            except:
                user_id = data['user_id']
            
            current_user = users_collection.find_one({'_id': user_id})
            if not current_user:
                return jsonify({'error': 'Invalid token - user not found'}), 401
                
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401
        except Exception as e:
            return jsonify({'error': f'Token validation error: {str(e)}'}), 401
        
        return f(current_user, *args, **kwargs)
    return decorated

@app.route('/')
def home():
    return jsonify({'message': 'Flask backend is running!'})

@app.route('/test', methods=['GET', 'POST'])
def test_route():
    if request.method == 'GET':
        return jsonify({'message': 'Test route working - GET method'})
    else:
        return jsonify({'message': 'Test route working - POST method', 'data': request.get_json()})

@auth_ns.route('/register')
class Register(Resource):
    def post(self):
        """Register a new user"""
        data = request.get_json()
        
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        role = data.get('role', 'user')
        
        if not username or not email or not password:
            return {'error': 'Username, email aur password required hai'}, 400
        
        # Check if user already exists
        if users_collection.find_one({'$or': [{'username': username}, {'email': email}]}):
            return {'error': 'Username ya email already exist karta hai'}, 400
        
        password_hash = generate_password_hash(password)
        
        # Create user using model
        user = User(username, email, password_hash, role)
        user_dict = user.to_dict()
        
        try:
            result = users_collection.insert_one(user_dict)
            return {
                'message': 'User successfully registered!',
                'user_id': str(result.inserted_id)
            }, 201
        
        except Exception as e:
            return {'error': f'Database error: {str(e)}'}, 500

@auth_ns.route('/login')
class Login(Resource):
    def post(self):
        """User login"""
        data = request.get_json()
        
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return {'error': 'Username aur password required hai'}, 400
        
        # Find user
        user = users_collection.find_one({'username': username})
        if not user or not check_password_hash(user['password_hash'], password):
            return {'error': 'Invalid credentials'}, 401
        
        # Generate JWT token
        token = jwt.encode({
            'user_id': str(user['_id']),
            'username': user['username'],
            'exp': datetime.utcnow() + timedelta(hours=24)
        }, app.config['JWT_SECRET_KEY'], algorithm='HS256')
        
        return {
            'message': 'Login successful!',
            'token': token,
            'user': {
                'id': str(user['_id']),
                'username': user['username'],
                'email': user['email']
            }
        }, 200

@app.route('/auth/role', methods=['GET'])
@token_required
def get_role(current_user):
    return jsonify({
        'role': current_user.get('role', 'user'),
        'username': current_user['username']
    }), 200

@app.route('/user/profile', methods=['GET'])
@token_required
def get_user_profile(current_user):
    return jsonify({
        'user': {
            'id': str(current_user['_id']),
            'username': current_user['username'],
            'email': current_user['email'],
            'role': current_user.get('role', 'user'),
            'photo_url': current_user.get('photo_url', None)
        }
    }), 200

@app.route('/user/profile', methods=['PUT'])
@token_required
def update_user_profile(current_user):
    """Update user profile (username, email, etc.)"""
    try:
        data = request.get_json()
        
        # Fields that can be updated
        update_fields = {}
        
        # Update username
        if 'username' in data:
            new_username = data['username'].strip()
            if not new_username or len(new_username) < 3:
                return jsonify({'error': 'Username must be at least 3 characters'}), 400
            
            # Check if username is already taken by another user
            existing_user = users_collection.find_one({
                'username': new_username,
                '_id': {'$ne': current_user['_id']}
            })
            if existing_user:
                return jsonify({'error': 'Username already taken'}), 409
            
            update_fields['username'] = new_username
        
        # Update email (optional)
        if 'email' in data:
            new_email = data['email'].strip()
            if not new_email:
                return jsonify({'error': 'Email cannot be empty'}), 400
            
            # Check if email is already taken by another user
            existing_user = users_collection.find_one({
                'email': new_email,
                '_id': {'$ne': current_user['_id']}
            })
            if existing_user:
                return jsonify({'error': 'Email already taken'}), 409
            
            update_fields['email'] = new_email
        
        if not update_fields:
            return jsonify({'error': 'No fields to update'}), 400
        
        # Update the database
        update_fields['updated_at'] = datetime.utcnow()
        users_collection.update_one(
            {'_id': current_user['_id']},
            {'$set': update_fields}
        )
        
        return jsonify({
            'message': 'Profile updated successfully',
            'user': {
                'username': update_fields.get('username', current_user['username']),
                'email': update_fields.get('email', current_user['email'])
            }
        }), 200
    
    except Exception as e:
        print(f"Profile update error: {str(e)}")
        return jsonify({'error': f'Update failed: {str(e)}'}), 500

@app.route('/user/profile/picture', methods=['POST'])
@token_required
def upload_profile_picture(current_user):
    """Upload profile picture to Cloudinary - accepts JSON with base64 or multipart file"""
    try:
        user_id = str(current_user['_id'])
        print(f"📸 Starting profile picture upload for user: {user_id}")
        
        photo_url = None
        
        # Check if it's JSON with base64 data
        if request.is_json:
            data = request.get_json()
            if 'image_data' in data:
                print("📸 Processing base64 image data")
                image_data = data['image_data']
                extension = data.get('extension', 'png')
                
                try:
                    # Upload to Cloudinary directly with base64
                    upload_result = cloudinary.uploader.upload(
                        image_data,
                        folder=f'isl_platform/{user_id}',
                        resource_type='auto',
                        public_id=f'profile_pic_{int(datetime.utcnow().timestamp())}'
                    )
                    photo_url = upload_result['secure_url']
                    print(f"✅ Base64 upload successful: {photo_url}")
                except Exception as upload_error:
                    print(f"❌ Cloudinary base64 upload error: {str(upload_error)}")
                    import traceback
                    traceback.print_exc()
                    return jsonify({'error': f'Upload failed: {str(upload_error)}'}), 500
            else:
                return jsonify({'error': 'No image_data field in JSON'}), 400
        
        # Check if it's a file upload
        elif 'file' in request.files:
            file = request.files['file']
            print(f"📦 File received: {file.filename}")
            
            if file.filename == '':
                print("❌ No file selected")
                return jsonify({'error': 'No file selected'}), 400
            
            if file and allowed_file(file.filename):
                print(f"📦 Uploading file: {file.filename}")
                try:
                    # Cloudinary accepts file objects directly
                    upload_result = cloudinary.uploader.upload(
                        file.stream,
                        folder=f'isl_platform/{user_id}',
                        resource_type='auto',
                        public_id=f'profile_pic_{int(datetime.utcnow().timestamp())}'
                    )
                    photo_url = upload_result['secure_url']
                    print(f"✅ File upload successful: {photo_url}")
                except Exception as upload_error:
                    print(f"❌ Cloudinary file upload error: {str(upload_error)}")
                    import traceback
                    traceback.print_exc()
                    return jsonify({'error': f'Upload failed: {str(upload_error)}'}), 500
            else:
                print(f"❌ Invalid file type: {file.filename}")
                return jsonify({'error': 'Invalid file type. Allowed: png, jpg, jpeg, gif, webp'}), 400
        
        else:
            print("❌ No file or image data provided")
            return jsonify({'error': 'No file or image data provided'}), 400
        
        # Update user in database with Cloudinary URL
        if photo_url:
            print(f"💾 Updating user document in MongoDB")
            update_result = users_collection.update_one(
                {'_id': current_user['_id']},
                {'$set': {'photo_url': photo_url, 'updated_at': datetime.utcnow()}}
            )
            print(f"✅ Database updated: {update_result.modified_count} document(s) modified")
            
            return jsonify({
                'message': 'Profile picture updated successfully',
                'photo_url': photo_url
            }), 200
        else:
            return jsonify({'error': 'Failed to generate photo URL'}), 500
    
    except Exception as e:
        print(f"❌ Upload error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/uploads/profile_pics/<filename>', methods=['GET'])
def serve_profile_picture(filename):
    """Serve uploaded profile pictures"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/users/all', methods=['GET'])
def get_all_users_data():
    """Get all users data and print to console"""
    try:
        users = list(users_collection.find())
        
        # Convert ObjectId to string and remove password hash
        for user in users:
            user['_id'] = str(user['_id'])
            if 'password_hash' in user:
                del user['password_hash']
        
        print("=== ALL USERS DATA ===")
        for user in users:
            print(f"ID: {user['_id']}")
            print(f"Username: {user['username']}")
            print(f"Email: {user['email']}")
            print(f"Role: {user.get('role', 'user')}")
            print(f"Created: {user.get('created_at', 'N/A')}")
            print("-" * 30)
        
        return jsonify({
            'users': users,
            'count': len(users)
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

# Video endpoints
@app.route('/videos', methods=['GET'])
def get_videos():
    category = request.args.get('category')
    
    # Build query
    query = {'is_public': True}
    if category:
        query['category'] = category
    
    try:
        videos = list(videos_collection.find(query))
        
        # Convert ObjectId to string
        for video in videos:
            video['_id'] = str(video['_id'])
            if video.get('user_id'):
                video['user_id'] = str(video['user_id'])
        
        return jsonify({
            'videos': videos,
            'count': len(videos)
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

@app.route('/videos/<video_id>', methods=['GET'])
def get_video(video_id):
    try:
        # Validate ObjectId format
        if len(video_id) != 24:
            return jsonify({'error': 'Invalid video ID format - must be 24 characters'}), 400
            
        if not ObjectId.is_valid(video_id):
            return jsonify({'error': 'Invalid video ID format'}), 400
        
        video = videos_collection.find_one({'_id': ObjectId(video_id)})
        
        if not video:
            return jsonify({'error': 'Video not found'}), 404
        
        # Convert ObjectId to string
        video['_id'] = str(video['_id'])
        if video.get('user_id'):
            video['user_id'] = str(video['user_id'])
        
        return jsonify({'video': video}), 200
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

@app.route('/videos', methods=['POST'])
@token_required
def create_video(current_user):
    data = request.get_json()
    
    title = data.get('title')
    url = data.get('url')
    category = data.get('category')
    duration = data.get('duration', 0)
    
    if not title or not url:
        return jsonify({'error': 'Title aur URL required hai'}), 400
    
    # Create video using model
    video = Video(title, url, duration, str(current_user['_id']), category)
    video_dict = video.to_dict()
    
    try:
        result = videos_collection.insert_one(video_dict)
        return jsonify({
            'message': 'Video successfully created!',
            'video_id': str(result.inserted_id)
        }), 201
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

# Writing pad endpoints
@app.route('/glyphs/<letter>', methods=['GET'])
def get_glyph(letter):
    try:
        # Convert to uppercase for consistency
        letter = letter.upper()
        
        # Validate single letter
        if len(letter) != 1 or not letter.isalpha():
            return jsonify({'error': 'Invalid letter - must be single alphabet character'}), 400
        
        glyph = glyphs_collection.find_one({'letter': letter})
        
        if not glyph:
            # Return default glyph structure if not found
            return jsonify({
                'letter': letter,
                'strokes': [],
                'guidelines': {
                    'baseline': 0.8,
                    'midline': 0.5,
                    'topline': 0.2
                },
                'message': 'Glyph data not found - using default'
            }), 200
        
        # Convert ObjectId to string
        glyph['_id'] = str(glyph['_id'])
        
        return jsonify({'glyph': glyph}), 200
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

@app.route('/practice/submit', methods=['POST'])
@token_required
def submit_practice(current_user):
    data = request.get_json()
    
    letter = data.get('letter')
    strokes = data.get('strokes', [])
    language = data.get('language', 'ISL')  # Get language from request
    session_id = data.get('session_id')
    
    if not letter or not strokes:
        return jsonify({'error': 'Letter aur strokes required hai'}), 400
    
    try:
        # Calculate basic score (placeholder logic)
        score = min(100, len(strokes) * 10)  # Simple scoring
        
        # Create practice session with language
        practice_session = PracticeSession(
            user_id=str(current_user['_id']),
            video_id=None,  # For writing practice
            session_type='writing_practice',
            language=language
        )
        practice_session.score = score
        practice_session.completed = True
        practice_session.notes = f"Letter: {letter}, Strokes: {len(strokes)}"
        
        session_dict = practice_session.to_dict()
        session_dict['letter'] = letter
        session_dict['strokes'] = strokes
        
        result = practice_sessions_collection.insert_one(session_dict)
        
        # Log analytics event with language
        analytics_event = AnalyticsEvent(
            user_id=str(current_user['_id']),
            event_type='practice_submit',
            event_data={
                'letter': letter,
                'score': score,
                'stroke_count': len(strokes),
                'language': language
            }
        )
        analytics_events_collection.insert_one(analytics_event.to_dict())
        
        return jsonify({
            'message': 'Practice submitted successfully!',
            'session_id': str(result.inserted_id),
            'score': score,
            'feedback': 'Good job!' if score > 50 else 'Keep practicing!'
        }), 201
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

@app.route('/practice/score', methods=['GET'])
@token_required
def get_practice_scores(current_user):
    try:
        # Get recent practice sessions
        sessions = list(practice_sessions_collection.find({
            'user_id': str(current_user['_id']),
            'session_type': 'writing_practice'
        }).sort('created_at', -1).limit(10))
        
        # Convert ObjectId to string
        for session in sessions:
            session['_id'] = str(session['_id'])
        
        # Calculate average score
        total_score = sum(session.get('score', 0) for session in sessions)
        avg_score = total_score / len(sessions) if sessions else 0
        
        return jsonify({
            'sessions': sessions,
            'average_score': round(avg_score, 2),
            'total_sessions': len(sessions)
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

# Alphabet & Numeracy Learning endpoints
@app.route('/alphabet/list', methods=['GET'])
def get_alphabet_list():
    try:
        # Generate A-Z and 0-9 list
        alphabet_list = []
        
        # Add A-Z
        for i in range(26):
            letter = chr(ord('A') + i)
            alphabet_list.append({
                'character': letter,
                'type': 'letter',
                'order': i + 1
            })
        
        # Add 0-9
        for i in range(10):
            alphabet_list.append({
                'character': str(i),
                'type': 'number',
                'order': i + 27
            })
        
        return jsonify({
            'alphabet': alphabet_list,
            'total_count': len(alphabet_list),
            'letters_count': 26,
            'numbers_count': 10
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Error: {str(e)}'}), 500

@app.route('/alphabet/<character>', methods=['GET'])
def get_alphabet_character(character):
    try:
        # Validate character
        character = character.upper()
        if len(character) != 1 or not (character.isalpha() or character.isdigit()):
            return jsonify({'error': 'Invalid character - must be single letter or digit'}), 400
        
        # Get video ID from ASL mapping
        video_id = None
        video_url = None
        
        if character.isalpha() and 'alphabet' in ASL_VIDEO_MAPPING:
            video_id = ASL_VIDEO_MAPPING['alphabet'].get(character)
        elif character.isdigit() and 'numbers' in ASL_VIDEO_MAPPING:
            video_id = ASL_VIDEO_MAPPING['numbers'].get(character)
        
        if video_id:
            video_url = get_video_url(video_id)
        
        # Get ISL data from database
        alphabet_data = alphabet_collection.find_one({'character': character})
        
        if not alphabet_data:
            # Return default structure with ASL video
            return jsonify({
                'character': character,
                'type': 'letter' if character.isalpha() else 'number',
                'asl_video_url': video_url,
                'asl_video_id': video_id,
                'isl_video_url': f'/videos/isl/{character.lower()}.mp4',
                'tracing_data': {
                    'strokes': [],
                    'guidelines': {
                        'baseline': 0.8,
                        'midline': 0.5,
                        'topline': 0.2
                    }
                },
                'pronunciation': character.lower(),
                'message': 'ASL video available, ISL data from defaults'
            }), 200
        
        # Convert ObjectId to string
        alphabet_data['_id'] = str(alphabet_data['_id'])
        alphabet_data['asl_video_url'] = video_url
        alphabet_data['asl_video_id'] = video_id
        
        return jsonify({
            'character_data': alphabet_data
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

@app.route('/writing/practice', methods=['POST'])
@token_required
def writing_practice(current_user):
    data = request.get_json()
    
    character = data.get('character')
    strokes = data.get('strokes', [])
    practice_type = data.get('practice_type', 'tracing')  # tracing, freehand
    
    if not character or not strokes:
        return jsonify({'error': 'Character aur strokes required hai'}), 400
    
    try:
        # Calculate score based on stroke accuracy
        score = min(100, len(strokes) * 8)  # Simple scoring for writing
        
        # Create practice session
        practice_session = PracticeSession(
            user_id=str(current_user['_id']),
            video_id=None,
            session_type='writing_practice'
        )
        practice_session.score = score
        practice_session.completed = True
        practice_session.notes = f"Character: {character}, Type: {practice_type}, Strokes: {len(strokes)}"
        
        session_dict = practice_session.to_dict()
        session_dict['character'] = character
        session_dict['strokes'] = strokes
        session_dict['practice_type'] = practice_type
        
        result = practice_sessions_collection.insert_one(session_dict)
        
        # Log analytics
        analytics_event = AnalyticsEvent(
            user_id=str(current_user['_id']),
            event_type='writing_practice',
            event_data={
                'character': character,
                'practice_type': practice_type,
                'score': score,
                'stroke_count': len(strokes)
            }
        )
        analytics_events_collection.insert_one(analytics_event.to_dict())
        
        return jsonify({
            'message': 'Writing practice submitted successfully!',
            'session_id': str(result.inserted_id),
            'score': score,
            'feedback': 'Excellent!' if score > 80 else 'Good job!' if score > 50 else 'Keep practicing!'
        }), 201
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

# Vocabulary & Sentence Builder endpoints
@app.route('/vocabulary/<letter>', methods=['GET'])
def get_vocabulary_by_letter(letter):
    try:
        # Validate letter
        letter = letter.upper()
        if len(letter) != 1 or not letter.isalpha():
            return jsonify({'error': 'Invalid letter - must be single alphabet character'}), 400
        
        # Get words starting with the letter
        words = list(vocabulary_collection.find({'starting_letter': letter}))
        
        if not words:
            # Return sample words if not found in database
            sample_words = {
                'A': ['Apple', 'Ant', 'Air'],
                'B': ['Ball', 'Book', 'Bird'],
                'C': ['Cat', 'Car', 'Cup'],
                'D': ['Dog', 'Door', 'Duck'],
                'E': ['Egg', 'Eye', 'Ear']
            }
            
            default_words = sample_words.get(letter, [f'{letter}word1', f'{letter}word2'])
            words_data = []
            
            for word in default_words:
                words_data.append({
                    'word': word,
                    'meaning': f'Meaning of {word}',
                    'isl_video_url': f'/videos/vocabulary/{word.lower()}.mp4',
                    'difficulty': 'beginner',
                    'category': 'general'
                })
            
            return jsonify({
                'letter': letter,
                'words': words_data,
                'count': len(words_data),
                'message': 'Sample data - vocabulary not found in database'
            }), 200
        
        # Convert ObjectId to string
        for word in words:
            word['_id'] = str(word['_id'])
        
        return jsonify({
            'letter': letter,
            'words': words,
            'count': len(words)
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

@app.route('/sentences/<level>', methods=['GET'])
def get_sentences_by_level(level):
    try:
        # Validate level
        valid_levels = ['beginner', 'intermediate', 'advanced']
        if level not in valid_levels:
            return jsonify({'error': f'Invalid level - must be one of: {valid_levels}'}), 400
        
        # Get sentences by level
        sentences = list(sentences_collection.find({'level': level}).limit(10))
        
        if not sentences:
            # Return sample sentences if not found
            sample_sentences = {
                'beginner': [
                    {'sentence': 'I am happy.', 'words_count': 3},
                    {'sentence': 'The cat is big.', 'words_count': 4},
                    {'sentence': 'She likes books.', 'words_count': 3}
                ],
                'intermediate': [
                    {'sentence': 'The children are playing in the park.', 'words_count': 7},
                    {'sentence': 'My mother cooks delicious food.', 'words_count': 5},
                    {'sentence': 'We went to the market yesterday.', 'words_count': 6}
                ],
                'advanced': [
                    {'sentence': 'The weather forecast predicts heavy rainfall tomorrow.', 'words_count': 8},
                    {'sentence': 'Technology has revolutionized modern communication methods.', 'words_count': 7},
                    {'sentence': 'Environmental conservation requires collective global efforts.', 'words_count': 7}
                ]
            }
            
            default_sentences = sample_sentences.get(level, [])
            sentences_data = []
            
            for i, sent in enumerate(default_sentences):
                sentences_data.append({
                    'id': f'sample_{i+1}',
                    'sentence': sent['sentence'],
                    'level': level,
                    'words_count': sent['words_count'],
                    'isl_video_url': f'/videos/sentences/{level}_{i+1}.mp4',
                    'difficulty_score': {'beginner': 1, 'intermediate': 5, 'advanced': 8}[level]
                })
            
            return jsonify({
                'level': level,
                'sentences': sentences_data,
                'count': len(sentences_data),
                'message': 'Sample data - sentences not found in database'
            }), 200
        
        # Convert ObjectId to string
        for sentence in sentences:
            sentence['_id'] = str(sentence['_id'])
        
        return jsonify({
            'level': level,
            'sentences': sentences,
            'count': len(sentences)
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

@app.route('/practice/sentence', methods=['POST'])
@token_required
def practice_sentence(current_user):
    data = request.get_json()
    
    sentence_id = data.get('sentence_id')
    user_answer = data.get('user_answer')
    correct_answer = data.get('correct_answer')
    practice_type = data.get('practice_type', 'translation')  # translation, comprehension, formation
    
    if not sentence_id or not user_answer:
        return jsonify({'error': 'Sentence ID aur user answer required hai'}), 400
    
    try:
        # Calculate score based on answer accuracy
        if correct_answer:
            # Simple string similarity check
            user_words = set(user_answer.lower().split())
            correct_words = set(correct_answer.lower().split())
            
            if user_words == correct_words:
                score = 100
            else:
                # Calculate partial score
                common_words = user_words.intersection(correct_words)
                score = int((len(common_words) / len(correct_words)) * 100) if correct_words else 0
        else:
            score = 75  # Default score when no correct answer provided
        
        # Create practice session
        practice_session = PracticeSession(
            user_id=str(current_user['_id']),
            video_id=None,
            session_type='sentence_practice'
        )
        practice_session.score = score
        practice_session.completed = True
        practice_session.notes = f"Sentence ID: {sentence_id}, Type: {practice_type}"
        
        session_dict = practice_session.to_dict()
        session_dict['sentence_id'] = sentence_id
        session_dict['user_answer'] = user_answer
        session_dict['correct_answer'] = correct_answer
        session_dict['practice_type'] = practice_type
        
        result = practice_sessions_collection.insert_one(session_dict)
        
        # Log analytics
        analytics_event = AnalyticsEvent(
            user_id=str(current_user['_id']),
            event_type='sentence_practice',
            event_data={
                'sentence_id': sentence_id,
                'practice_type': practice_type,
                'score': score,
                'answer_length': len(user_answer.split())
            }
        )
        analytics_events_collection.insert_one(analytics_event.to_dict())
        
        return jsonify({
            'message': 'Sentence practice submitted successfully!',
            'session_id': str(result.inserted_id),
            'score': score,
            'feedback': 'Perfect!' if score == 100 else 'Good job!' if score > 70 else 'Keep practicing!',
            'is_correct': score == 100
        }), 201
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

# AI Bridge endpoints
@app.route('/ai/text-to-sign', methods=['POST'])
@token_required
def text_to_sign(current_user):
    data = request.get_json()
    
    text = data.get('text')
    language = data.get('language', 'en')
    
    if not text:
        return jsonify({'error': 'Text required hai'}), 400
    
    try:
        # Placeholder AI processing - replace with actual AI service
        sign_sequence = []
        words = text.lower().split()
        
        for word in words:
            sign_sequence.append({
                'word': word,
                'sign_video_url': f'/videos/signs/{word}.mp4',
                'duration': len(word) * 0.5,  # Placeholder duration
                'hand_positions': []  # Placeholder for hand position data
            })
        
        # Log analytics
        analytics_event = AnalyticsEvent(
            user_id=str(current_user['_id']),
            event_type='text_to_sign',
            event_data={
                'text': text,
                'language': language,
                'word_count': len(words)
            }
        )
        analytics_events_collection.insert_one(analytics_event.to_dict())
        
        return jsonify({
            'message': 'Text converted to sign language',
            'original_text': text,
            'sign_sequence': sign_sequence,
            'total_duration': sum(sign['duration'] for sign in sign_sequence)
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'AI processing error: {str(e)}'}), 500

@app.route('/ai/sign-to-text', methods=['POST'])
@token_required
def sign_to_text(current_user):
    data = request.get_json()
    
    video_data = data.get('video_data')  # Base64 or video file path
    hand_positions = data.get('hand_positions', [])
    
    if not video_data and not hand_positions:
        return jsonify({'error': 'Video data ya hand positions required hai'}), 400
    
    try:
        # Placeholder AI processing - replace with actual AI service
        recognized_words = ['hello', 'world']  # Placeholder recognition
        confidence_score = 0.85
        
        recognized_text = ' '.join(recognized_words)
        
        # Log analytics
        analytics_event = AnalyticsEvent(
            user_id=str(current_user['_id']),
            event_type='sign_to_text',
            event_data={
                'recognized_text': recognized_text,
                'confidence': confidence_score,
                'word_count': len(recognized_words)
            }
        )
        analytics_events_collection.insert_one(analytics_event.to_dict())
        
        return jsonify({
            'message': 'Sign language converted to text',
            'recognized_text': recognized_text,
            'confidence_score': confidence_score,
            'recognized_words': recognized_words
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'AI processing error: {str(e)}'}), 500

@app.route('/ai/speech-to-sign', methods=['POST'])
@token_required
def speech_to_sign(current_user):
    data = request.get_json()
    
    audio_data = data.get('audio_data')  # Base64 or audio file path
    language = data.get('language', 'en')
    
    if not audio_data:
        return jsonify({'error': 'Audio data required hai'}), 400
    
    try:
        # Placeholder AI processing - replace with actual AI service
        # Step 1: Speech to text
        transcribed_text = "hello how are you"  # Placeholder transcription
        
        # Step 2: Text to sign
        words = transcribed_text.split()
        sign_sequence = []
        
        for word in words:
            sign_sequence.append({
                'word': word,
                'sign_video_url': f'/videos/signs/{word}.mp4',
                'duration': len(word) * 0.5,
                'hand_positions': []
            })
        
        # Log analytics
        analytics_event = AnalyticsEvent(
            user_id=str(current_user['_id']),
            event_type='speech_to_sign',
            event_data={
                'transcribed_text': transcribed_text,
                'language': language,
                'word_count': len(words)
            }
        )
        analytics_events_collection.insert_one(analytics_event.to_dict())
        
        return jsonify({
            'message': 'Speech converted to sign language',
            'transcribed_text': transcribed_text,
            'sign_sequence': sign_sequence,
            'total_duration': sum(sign['duration'] for sign in sign_sequence)
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'AI processing error: {str(e)}'}), 500

# STEM Learning endpoints
@app.route('/stem/modules', methods=['GET'])
def get_stem_modules():
    try:
        # Get STEM modules from database
        modules = list(stem_modules_collection.find())
        
        if not modules:
            # Return sample STEM modules if not found
            sample_modules = [
                {
                    'id': 'math_basic',
                    'title': 'Basic Mathematics',
                    'subject': 'math',
                    'level': 'beginner',
                    'topics': ['Addition', 'Subtraction', 'Multiplication', 'Division'],
                    'lessons_count': 12
                },
                {
                    'id': 'science_plants',
                    'title': 'Plant Biology',
                    'subject': 'science',
                    'level': 'intermediate',
                    'topics': ['Photosynthesis', 'Plant Parts', 'Growth'],
                    'lessons_count': 8
                },
                {
                    'id': 'math_geometry',
                    'title': 'Basic Geometry',
                    'subject': 'math',
                    'level': 'intermediate',
                    'topics': ['Shapes', 'Angles', 'Area', 'Perimeter'],
                    'lessons_count': 15
                }
            ]
            
            return jsonify({
                'modules': sample_modules,
                'count': len(sample_modules),
                'subjects': ['math', 'science'],
                'message': 'Sample data - STEM modules not found in database'
            }), 200
        
        # Convert ObjectId to string
        for module in modules:
            module['_id'] = str(module['_id'])
        
        return jsonify({
            'modules': modules,
            'count': len(modules)
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

@app.route('/stem/lesson/<lesson_id>', methods=['GET'])
def get_stem_lesson(lesson_id):
    try:
        # Validate lesson_id
        if len(lesson_id) == 24 and ObjectId.is_valid(lesson_id):
            lesson = stem_lessons_collection.find_one({'_id': ObjectId(lesson_id)})
        else:
            lesson = stem_lessons_collection.find_one({'lesson_id': lesson_id})
        
        if not lesson:
            # Return sample lesson if not found
            sample_lesson = {
                'lesson_id': lesson_id,
                'title': f'Sample Lesson {lesson_id}',
                'subject': 'math',
                'module_id': 'math_basic',
                'content': {
                    'text': 'This is a sample lesson content about basic mathematics.',
                    'examples': ['2 + 2 = 4', '5 - 3 = 2'],
                    'key_points': ['Addition combines numbers', 'Subtraction finds difference']
                },
                'isl_video_url': f'/videos/stem/lessons/{lesson_id}.mp4',
                'duration': 300,  # 5 minutes
                'difficulty': 'beginner',
                'prerequisites': [],
                'message': 'Sample data - lesson not found in database'
            }
            
            return jsonify({
                'lesson': sample_lesson
            }), 200
        
        # Convert ObjectId to string
        lesson['_id'] = str(lesson['_id'])
        
        return jsonify({
            'lesson': lesson
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

@app.route('/stem/questions/<lesson_id>', methods=['GET'])
def get_stem_questions(lesson_id):
    try:
        # Get questions for the lesson
        questions = list(stem_questions_collection.find({'lesson_id': lesson_id}))
        
        if not questions:
            # Generate sample auto-generated questions
            sample_questions = [
                {
                    'id': f'{lesson_id}_q1',
                    'lesson_id': lesson_id,
                    'question': 'What is 5 + 3?',
                    'type': 'multiple_choice',
                    'options': ['6', '7', '8', '9'],
                    'correct_answer': '8',
                    'difficulty': 'easy',
                    'points': 10
                },
                {
                    'id': f'{lesson_id}_q2',
                    'lesson_id': lesson_id,
                    'question': 'Solve: 12 - 4 = ?',
                    'type': 'fill_blank',
                    'correct_answer': '8',
                    'difficulty': 'easy',
                    'points': 10
                },
                {
                    'id': f'{lesson_id}_q3',
                    'lesson_id': lesson_id,
                    'question': 'Which operation is used to combine numbers?',
                    'type': 'multiple_choice',
                    'options': ['Addition', 'Subtraction', 'Division', 'None'],
                    'correct_answer': 'Addition',
                    'difficulty': 'medium',
                    'points': 15
                }
            ]
            
            return jsonify({
                'lesson_id': lesson_id,
                'questions': sample_questions,
                'count': len(sample_questions),
                'total_points': sum(q['points'] for q in sample_questions),
                'message': 'Auto-generated sample questions - not found in database'
            }), 200
        
        # Convert ObjectId to string
        for question in questions:
            question['_id'] = str(question['_id'])
        
        return jsonify({
            'lesson_id': lesson_id,
            'questions': questions,
            'count': len(questions),
            'total_points': sum(q.get('points', 0) for q in questions)
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500

# English ↔ ISL Converter (CORE) endpoints
@app.route('/convert/text-to-sign', methods=['POST'])
@token_required
def convert_text_to_sign(current_user):
    """Convert text to ISL signs"""
    data = request.get_json()
    
    text = data.get('text')
    language = data.get('language', 'en')
    speed = data.get('speed', 'normal')  # slow, normal, fast
    
    if not text:
        return jsonify({'error': 'Text required hai'}), 400
    
    try:
        # Enhanced ISL conversion processing
        words = text.lower().split()
        isl_sequence = []
        
        for i, word in enumerate(words):
            isl_sequence.append({
                'word': word,
                'order': i + 1,
                'isl_video_url': f'/videos/isl/words/{word}.mp4',
                'duration': len(word) * 0.6 if speed == 'normal' else len(word) * 0.8 if speed == 'slow' else len(word) * 0.4,
                'hand_positions': [],
                'facial_expressions': 'neutral'
            })
        
        # Log conversion analytics
        analytics_event = AnalyticsEvent(
            user_id=str(current_user['_id']),
            event_type='text_to_isl_conversion',
            event_data={
                'original_text': text,
                'word_count': len(words),
                'language': language,
                'speed': speed
            }
        )
        analytics_events_collection.insert_one(analytics_event.to_dict())
        
        return jsonify({
            'message': 'Text successfully converted to ISL',
            'original_text': text,
            'isl_sequence': isl_sequence,
            'total_duration': sum(sign['duration'] for sign in isl_sequence),
            'word_count': len(words),
            'conversion_id': str(analytics_event.to_dict().get('_id', 'temp_id'))
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Conversion error: {str(e)}'}), 500

@app.route('/convert/sign-to-text', methods=['POST'])
@token_required
def convert_sign_to_text(current_user):
    data = request.get_json()
    
    video_data = data.get('video_data')  # Base64 encoded video
    image_data = data.get('image_data')  # Base64 encoded image
    camera_input = data.get('camera_input', True)
    confidence_threshold = data.get('confidence_threshold', 0.9)
    top_k = data.get('top_k', 1)  # Number of top predictions to return
    
    if not video_data and not image_data:
        return jsonify({'error': 'Video data or image data required for sign recognition'}), 400
    
    try:
        # Call AI Model API for sign recognition
        import requests
        import base64
        import io
        
        ai_model_url = 'http://localhost:8000/recognize/image'
        
        if image_data:
            # Process image data
            try:
                # Remove data URL prefix if present
                if 'base64,' in image_data:
                    image_data = image_data.split('base64,')[1]
                
                # Decode base64 image
                image_bytes = base64.b64decode(image_data)
                
                # Send to AI model
                files = {'file': ('image.jpg', io.BytesIO(image_bytes), 'image/jpeg')}
                params = {'top_k': top_k}
                
                response = requests.post(ai_model_url, files=files, params=params, timeout=10)
                
                if response.status_code == 200:
                    ai_result = response.json()
                    predictions = ai_result.get('predictions', [])
                    
                    # Filter by confidence threshold
                    filtered_results = []
                    for pred in predictions:
                        if pred['confidence'] >= confidence_threshold:
                            filtered_results.append({
                                'sign': pred['label'],
                                'confidence': pred['confidence'],
                                'timestamp': datetime.utcnow().isoformat()
                            })
                    
                    recognized_text = ' '.join([result['sign'] for result in filtered_results])
                    avg_confidence = sum([result['confidence'] for result in filtered_results]) / len(filtered_results) if filtered_results else 0
                    
                else:
                    # Fallback to mock recognition if AI model fails
                    recognized_text = 'Hello'
                    filtered_results = [{'sign': 'Hello', 'confidence': 0.85, 'timestamp': datetime.utcnow().isoformat()}]
                    avg_confidence = 0.85
                    
            except Exception as ai_error:
                print(f"AI Model Error: {ai_error}")
                # Fallback recognition
                recognized_text = 'Hello'
                filtered_results = [{'sign': 'Hello', 'confidence': 0.75, 'timestamp': datetime.utcnow().isoformat()}]
                avg_confidence = 0.75
        else:
            # Video processing (placeholder)
            recognized_text = 'Hello World'
            filtered_results = [
                {'sign': 'Hello', 'confidence': 0.9, 'timestamp': datetime.utcnow().isoformat()},
                {'sign': 'World', 'confidence': 0.8, 'timestamp': datetime.utcnow().isoformat()}
            ]
            avg_confidence = 0.85
        
        # Log recognition analytics
        analytics_event = AnalyticsEvent(
            user_id=str(current_user['_id']),
            event_type='isl_to_text_conversion',
            event_data={
                'recognized_text': recognized_text,
                'confidence_threshold': confidence_threshold,
                'signs_detected': len(filtered_results),
                'avg_confidence': avg_confidence,
                'input_type': 'image' if image_data else 'video'
            }
        )
        analytics_events_collection.insert_one(analytics_event.to_dict())
        
        return jsonify({
            'message': 'ISL signs successfully converted to text',
            'recognized_text': recognized_text,
            'detailed_results': filtered_results,
            'average_confidence': round(avg_confidence, 2),
            'signs_detected': len(filtered_results),
            'conversion_id': str(analytics_event.to_dict().get('_id', 'temp_id')),
            'ai_model_status': 'connected'
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Recognition error: {str(e)}'}), 500

@app.route('/convert/speech-to-sign', methods=['POST'])
@token_required
def convert_speech_to_sign(current_user):
    data = request.get_json()
    
    audio_data = data.get('audio_data')  # Base64 encoded audio
    language = data.get('language', 'en')
    speech_speed = data.get('speech_speed', 'normal')
    
    if not audio_data:
        return jsonify({'error': 'Audio data required hai for speech recognition'}), 400
    
    try:
        # Step 1: Speech to Text (Enhanced)
        transcribed_text = "hello how are you today"  # Mock transcription
        transcription_confidence = 0.92
        
        # Step 2: Text to ISL conversion
        words = transcribed_text.split()
        isl_sequence = []
        
        for i, word in enumerate(words):
            isl_sequence.append({
                'word': word,
                'order': i + 1,
                'isl_video_url': f'/videos/isl/words/{word}.mp4',
                'duration': len(word) * 0.5,
                'hand_positions': [],
                'facial_expressions': 'neutral',
                'difficulty': 'beginner'
            })
        
        # Log speech-to-ISL analytics
        analytics_event = AnalyticsEvent(
            user_id=str(current_user['_id']),
            event_type='speech_to_isl_conversion',
            event_data={
                'transcribed_text': transcribed_text,
                'transcription_confidence': transcription_confidence,
                'language': language,
                'word_count': len(words),
                'speech_speed': speech_speed
            }
        )
        analytics_events_collection.insert_one(analytics_event.to_dict())
        
        return jsonify({
            'message': 'Speech successfully converted to ISL',
            'transcribed_text': transcribed_text,
            'transcription_confidence': transcription_confidence,
            'isl_sequence': isl_sequence,
            'total_duration': sum(sign['duration'] for sign in isl_sequence),
            'word_count': len(words),
            'conversion_id': str(analytics_event.to_dict().get('_id', 'temp_id'))
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Speech conversion error: {str(e)}'}), 500

# Learning Analytics Dashboard endpoints
@app.route('/progress/overview', methods=['GET'])
@token_required
def get_progress_overview(current_user):
    try:
        user_id = str(current_user['_id'])
        
        # Get all practice sessions
        sessions = list(practice_sessions_collection.find({'user_id': user_id}))
        
        # Get analytics events
        events = list(analytics_events_collection.find({'user_id': user_id}).sort('created_at', -1).limit(50))
        
        # Calculate overall statistics
        total_sessions = len(sessions)
        completed_sessions = len([s for s in sessions if s.get('completed', False)])
        avg_score = sum(s.get('score', 0) for s in sessions) / total_sessions if total_sessions > 0 else 0
        
        # Activity by type
        activity_types = {}
        for session in sessions:
            session_type = session.get('session_type', 'unknown')
            activity_types[session_type] = activity_types.get(session_type, 0) + 1
        
        # Recent activity (last 7 days)
        week_ago = datetime.utcnow() - timedelta(days=7)
        recent_sessions = [s for s in sessions if s.get('created_at', datetime.min) > week_ago]
        
        # Learning streaks
        learning_days = set()
        for session in sessions:
            if session.get('created_at'):
                learning_days.add(session['created_at'].date() if hasattr(session['created_at'], 'date') else datetime.utcnow().date())
        
        return jsonify({
            'user_id': user_id,
            'overall_performance': {
                'total_sessions': total_sessions,
                'completed_sessions': completed_sessions,
                'completion_rate': round((completed_sessions / total_sessions * 100) if total_sessions > 0 else 0, 2),
                'average_score': round(avg_score, 2),
                'learning_streak_days': len(learning_days)
            },
            'activity_breakdown': activity_types,
            'recent_activity': {
                'last_7_days': len(recent_sessions),
                'sessions_this_week': recent_sessions[:5]  # Latest 5 sessions
            },
            'skill_areas': {
                'writing_practice': len([s for s in sessions if 'writing' in s.get('session_type', '')]),
                'vocabulary': len([e for e in events if 'vocabulary' in e.get('event_type', '')]),
                'stem_learning': len([e for e in events if 'stem' in e.get('event_type', '')]),
                'isl_conversion': len([e for e in events if 'isl' in e.get('event_type', '')])
            }
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Analytics error: {str(e)}'}), 500

@app.route('/progress/lesson/<lesson_id>', methods=['GET'])
@token_required
def get_lesson_progress(current_user, lesson_id):
    try:
        user_id = str(current_user['_id'])
        
        # Get lesson-specific sessions
        lesson_sessions = list(practice_sessions_collection.find({
            'user_id': user_id,
            '$or': [
                {'lesson_id': lesson_id},
                {'video_id': lesson_id},
                {'notes': {'$regex': lesson_id, '$options': 'i'}}
            ]
        }).sort('created_at', -1))
        
        # Get lesson-specific analytics events
        lesson_events = list(analytics_events_collection.find({
            'user_id': user_id,
            'event_data.lesson_id': lesson_id
        }).sort('created_at', -1))
        
        if not lesson_sessions and not lesson_events:
            # Return sample progress data
            return jsonify({
                'lesson_id': lesson_id,
                'progress': {
                    'completion_percentage': 0,
                    'attempts': 0,
                    'best_score': 0,
                    'average_score': 0,
                    'time_spent': 0,
                    'status': 'not_started'
                },
                'attempts_history': [],
                'learning_path': {
                    'current_step': 1,
                    'total_steps': 5,
                    'next_recommended': f'{lesson_id}_next'
                },
                'message': 'No progress data found - lesson not started'
            }), 200
        
        # Calculate lesson progress
        total_attempts = len(lesson_sessions)
        completed_attempts = len([s for s in lesson_sessions if s.get('completed', False)])
        scores = [s.get('score', 0) for s in lesson_sessions if s.get('score') is not None]
        
        best_score = max(scores) if scores else 0
        avg_score = sum(scores) / len(scores) if scores else 0
        
        # Calculate time spent
        total_time = sum(s.get('duration', 0) for s in lesson_sessions)
        
        # Determine completion percentage
        completion_percentage = min(100, (completed_attempts / max(1, total_attempts)) * 100)
        
        return jsonify({
            'lesson_id': lesson_id,
            'progress': {
                'completion_percentage': round(completion_percentage, 2),
                'attempts': total_attempts,
                'completed_attempts': completed_attempts,
                'best_score': best_score,
                'average_score': round(avg_score, 2),
                'time_spent_minutes': round(total_time / 60, 2),
                'status': 'completed' if completion_percentage >= 100 else 'in_progress' if completion_percentage > 0 else 'not_started'
            },
            'attempts_history': [
                {
                    'attempt_number': i + 1,
                    'score': session.get('score', 0),
                    'completed': session.get('completed', False),
                    'date': session.get('created_at', datetime.utcnow()).isoformat() if hasattr(session.get('created_at'), 'isoformat') else str(session.get('created_at', 'unknown'))
                }
                for i, session in enumerate(lesson_sessions[:10])  # Last 10 attempts
            ],
            'learning_path': {
                'current_step': min(5, max(1, int(completion_percentage / 20))),
                'total_steps': 5,
                'next_recommended': f'{lesson_id}_advanced' if completion_percentage >= 80 else f'{lesson_id}_practice'
            }
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Progress tracking error: {str(e)}'}), 500

@app.route('/reports/visual', methods=['GET'])
@token_required
def get_visual_reports(current_user):
    try:
        user_id = str(current_user['_id'])
        report_type = request.args.get('type', 'all')  # all, performance, activity, skills
        
        # Get user data
        sessions = list(practice_sessions_collection.find({'user_id': user_id}).sort('created_at', 1))
        events = list(analytics_events_collection.find({'user_id': user_id}).sort('created_at', 1))
        
        # Performance chart data (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_sessions = [s for s in sessions if s.get('created_at', datetime.min) > thirty_days_ago]
        
        performance_data = []
        for i, session in enumerate(recent_sessions[-20:]):  # Last 20 sessions
            performance_data.append({
                'session': i + 1,
                'score': session.get('score', 0),
                'date': session.get('created_at', datetime.utcnow()).strftime('%Y-%m-%d') if hasattr(session.get('created_at'), 'strftime') else 'unknown'
            })
        
        # Activity heatmap data (daily activity)
        activity_heatmap = {}
        for session in sessions:
            date_key = session.get('created_at', datetime.utcnow()).strftime('%Y-%m-%d') if hasattr(session.get('created_at'), 'strftime') else 'unknown'
            activity_heatmap[date_key] = activity_heatmap.get(date_key, 0) + 1
        
        # Skills radar chart data
        skills_data = {
            'writing': len([s for s in sessions if 'writing' in s.get('session_type', '')]),
            'vocabulary': len([e for e in events if 'vocabulary' in e.get('event_type', '')]),
            'stem': len([e for e in events if 'stem' in e.get('event_type', '')]),
            'isl_conversion': len([e for e in events if 'isl' in e.get('event_type', '')]),
            'sentence_practice': len([s for s in sessions if 'sentence' in s.get('session_type', '')])
        }
        
        # Progress pie chart
        session_types = {}
        for session in sessions:
            session_type = session.get('session_type', 'other')
            session_types[session_type] = session_types.get(session_type, 0) + 1
        
        return jsonify({
            'user_id': user_id,
            'charts': {
                'performance_line_chart': {
                    'title': 'Performance Over Time',
                    'data': performance_data,
                    'x_axis': 'session',
                    'y_axis': 'score'
                },
                'activity_heatmap': {
                    'title': 'Daily Learning Activity',
                    'data': activity_heatmap
                },
                'skills_radar_chart': {
                    'title': 'Skills Development',
                    'data': skills_data
                },
                'session_types_pie_chart': {
                    'title': 'Learning Activity Distribution',
                    'data': session_types
                }
            },
            'summary_stats': {
                'total_sessions': len(sessions),
                'total_events': len(events),
                'active_days': len(set(s.get('created_at', datetime.utcnow()).strftime('%Y-%m-%d') for s in sessions if hasattr(s.get('created_at'), 'strftime'))),
                'avg_daily_sessions': round(len(sessions) / max(1, len(set(s.get('created_at', datetime.utcnow()).strftime('%Y-%m-%d') for s in sessions if hasattr(s.get('created_at'), 'strftime')))), 2)
            }
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Visual reports error: {str(e)}'}), 500

# Utility & System endpoints
@app.route('/health', methods=['GET'])
def health_check():
    try:
        # Check database connection
        db_status = 'connected'
        try:
            client.admin.command('ping')
        except Exception:
            db_status = 'disconnected'
        
        # Check collections
        collections_status = {}
        try:
            collections = ['users', 'videos', 'practice_sessions', 'analytics_events']
            for collection_name in collections:
                count = db[collection_name].count_documents({})
                collections_status[collection_name] = f'{count} documents'
        except Exception as e:
            collections_status = {'error': str(e)}
        
        # System info
        system_info = {
            'timestamp': datetime.utcnow().isoformat(),
            'uptime': 'running',
            'version': '1.0.0',
            'environment': os.getenv('ENVIRONMENT', 'development')
        }
        
        # Overall health status
        overall_status = 'healthy' if db_status == 'connected' else 'unhealthy'
        
        return jsonify({
            'status': overall_status,
            'database': {
                'status': db_status,
                'uri': MONGO_URI.split('@')[1] if '@' in MONGO_URI else 'local',  # Hide credentials
                'collections': collections_status
            },
            'system': system_info,
            'services': {
                'authentication': 'active',
                'file_storage': 'active',
                'analytics': 'active',
                'ai_processing': 'active'
            }
        }), 200 if overall_status == 'healthy' else 503
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Health check failed: {str(e)}',
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@app.route('/feedback', methods=['POST'])
@token_required
def submit_feedback(current_user):
    data = request.get_json()
    
    feedback_type = data.get('type', 'general')  # bug, feature, general, improvement
    message = data.get('message')
    rating = data.get('rating')  # 1-5 stars
    category = data.get('category', 'general')  # ui, performance, content, functionality
    
    if not message:
        return jsonify({'error': 'Feedback message required hai'}), 400
    
    try:
        # Create feedback document
        feedback_doc = {
            'user_id': str(current_user['_id']),
            'username': current_user.get('username', 'anonymous'),
            'type': feedback_type,
            'category': category,
            'message': message,
            'rating': rating,
            'status': 'submitted',
            'created_at': datetime.utcnow(),
            'user_agent': request.headers.get('User-Agent', 'unknown'),
            'ip_address': request.remote_addr
        }
        
        # Store feedback
        result = feedback_collection.insert_one(feedback_doc)
        
        # Log feedback analytics
        analytics_event = AnalyticsEvent(
            user_id=str(current_user['_id']),
            event_type='feedback_submitted',
            event_data={
                'feedback_type': feedback_type,
                'category': category,
                'rating': rating,
                'message_length': len(message)
            }
        )
        analytics_events_collection.insert_one(analytics_event.to_dict())
        
        return jsonify({
            'message': 'Feedback successfully submitted!',
            'feedback_id': str(result.inserted_id),
            'status': 'received',
            'thank_you': 'Thank you for helping us improve our platform!'
        }), 201
    
    except Exception as e:
        return jsonify({'error': f'Feedback submission error: {str(e)}'}), 500

@app.route('/users/all', methods=['GET'])
def get_all_users():
    try:
        users = list(users_collection.find())
        
        # Convert ObjectId to string and remove password hash
        for user in users:
            user['_id'] = str(user['_id'])
            if 'password_hash' in user:
                del user['password_hash']
        
        print("=== ALL USERS DATA ===")
        for user in users:
            print(f"ID: {user['_id']}")
            print(f"Username: {user['username']}")
            print(f"Email: {user['email']}")
            print(f"Role: {user.get('role', 'user')}")
            print(f"Created: {user.get('created_at', 'N/A')}")
            print("-" * 30)
        
        return jsonify({
            'users': users,
            'count': len(users)
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Database error: {str(e)}'}), 500


# ISL Images API endpoints
@app.route('/api/isl-images/<sign>', methods=['GET'])
def get_isl_image(sign):
    """Get ISL sign image"""
    try:
        # Path to your ISL images (update when you add actual images)
        image_path = f"static/isl-signs/{sign.upper()}.jpg"
        
        # For now, return a placeholder response
        return jsonify({
            'sign': sign.upper(),
            'image_url': f'/static/isl-signs/{sign.upper()}.jpg',
            'available': False,  # Set to True when you add actual images
            'message': 'Image placeholder - add actual ISL sign images to static/isl-signs/ folder'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/isl-data/available-signs', methods=['GET'])
def get_available_signs():
    """Get list of available ISL signs"""
    try:
        # Based on your AiModel/vectors directory structure
        letters = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z']
        words = ['Hello', 'Thankyou', 'Father', 'Mother', 'Husband', 'Wife']
        numbers = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10']
        
        return jsonify({
            'letters': letters,
            'words': words,
            'numbers': numbers,
            'total_signs': len(letters) + len(words) + len(numbers)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# User Progress endpoints
@app.route('/user/progress', methods=['GET'])
@token_required
def get_user_progress(current_user):
    """Get user's learning progress"""
    try:
        user_id = str(current_user['_id'])
        
        # Get user progress from database
        progress_data = db['user_progress'].find_one({'user_id': user_id})
        
        if not progress_data:
            # Create default progress structure
            default_progress = {
                'user_id': user_id,
                'subjects': {
                    'maths': {'completed_chapters': [], 'progress_percentage': 0},
                    'science': {'completed_chapters': [], 'progress_percentage': 0}
                },
                'created_at': datetime.utcnow(),
                'updated_at': datetime.utcnow()
            }
            db['user_progress'].insert_one(default_progress)
            progress_data = default_progress
        
        # Convert ObjectId to string if present
        if '_id' in progress_data:
            progress_data['_id'] = str(progress_data['_id'])
        
        return jsonify({
            'progress': progress_data.get('subjects', {}),
            'overall_progress': {
                'maths': progress_data.get('subjects', {}).get('maths', {}).get('progress_percentage', 0),
                'science': progress_data.get('subjects', {}).get('science', {}).get('progress_percentage', 0)
            }
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Progress fetch error: {str(e)}'}), 500

def _parse_created_at(value):
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace('Z', '+00:00')).replace(tzinfo=None)
        except ValueError:
            return None
    return None

@app.route('/user/analytics', methods=['GET'])
@token_required
def get_user_analytics(current_user):
    """Get user analytics including streak, signs learned, accuracy, hours, achievements"""
    try:
        user_id = str(current_user['_id'])
        
        # Prefer embedded data from user document if present
        embedded_sessions = current_user.get('practice_sessions')
        embedded_events = current_user.get('analytics_events')

        # Get all practice sessions for the user
        if isinstance(embedded_sessions, list) and embedded_sessions:
            sessions = embedded_sessions
        else:
            sessions = list(practice_sessions_collection.find({'user_id': user_id}))
        
        # Get analytics events
        if isinstance(embedded_events, list) and embedded_events:
            events = embedded_events
        else:
            events = list(analytics_events_collection.find({'user_id': user_id}).sort('created_at', -1))
        
        # Calculate learning streak (consecutive days)
        learning_dates = set()
        for session in sessions:
            created_at = _parse_created_at(session.get('created_at'))
            if created_at:
                learning_dates.add(created_at.date())
        
        # Calculate streak
        sorted_dates = sorted(learning_dates, reverse=True)
        streak = 0
        if sorted_dates:
            current_date = datetime.utcnow().date()
            for i, date in enumerate(sorted_dates):
                if i == 0 and date == current_date:
                    streak = 1
                elif i == 0 and date == current_date - timedelta(days=1):
                    streak = 1
                elif i > 0 and date == sorted_dates[i-1] - timedelta(days=1):
                    streak += 1
                else:
                    break
        
        # Count unique signs learned from practice sessions and events - SEPARATE BY LANGUAGE
        isl_signs = set()
        asl_signs = set()
        all_signs = set()
        
        for session in sessions:
            session_type = session.get('session_type', '').lower()
            language = session.get('language', 'ISL')
            
            if 'sign' in session_type or 'alphabet' in session_type:
                if session.get('character'):
                    all_signs.add(session['character'])
                    if language == 'ISL':
                        isl_signs.add(session['character'])
                    else:
                        asl_signs.add(session['character'])
                if session.get('notes'):
                    all_signs.add(session['notes'])
                    if language == 'ISL':
                        isl_signs.add(session['notes'])
                    else:
                        asl_signs.add(session['notes'])
        
        for event in events:
            event_data = event.get('event_data', {})
            language = event_data.get('language', 'ISL')
            
            if event_data.get('character'):
                all_signs.add(event_data['character'])
                if language == 'ISL':
                    isl_signs.add(event_data['character'])
                else:
                    asl_signs.add(event_data['character'])
            if event_data.get('word'):
                all_signs.add(event_data['word'])
                if language == 'ISL':
                    isl_signs.add(event_data['word'])
                else:
                    asl_signs.add(event_data['word'])
        
        # Calculate accuracy from scored sessions
        scored_sessions = [s for s in sessions if s.get('score') is not None]
        avg_accuracy = sum(s['score'] for s in scored_sessions) / len(scored_sessions) if scored_sessions else 85.0
        
        # Calculate total learning time (in hours)
        total_minutes = sum(session.get('duration', 0) for session in sessions)
        total_hours = total_minutes / 60
        
        # Calculate weekly learning time
        week_ago = datetime.utcnow() - timedelta(days=7)
        weekly_sessions = [s for s in sessions if _parse_created_at(s.get('created_at')) and _parse_created_at(s.get('created_at')) > week_ago]
        weekly_minutes = sum(s.get('duration', 0) for s in weekly_sessions)
        weekly_hours = weekly_minutes / 60
        
        # Calculate percentage increase from previous week
        two_weeks_ago = datetime.utcnow() - timedelta(days=14)
        prev_week_sessions = [s for s in sessions 
                     if _parse_created_at(s.get('created_at')) and two_weeks_ago < _parse_created_at(s.get('created_at')) <= week_ago]
        prev_weekly_minutes = sum(s.get('duration', 0) for s in prev_week_sessions)
        
        weekly_change = 0
        if prev_weekly_minutes > 0:
            weekly_change = ((weekly_minutes - prev_weekly_minutes) / prev_weekly_minutes) * 100
        elif weekly_minutes > 0:
            weekly_change = 100
        
        # Generate achievements based on actual performance
        achievements = []
        
        # Fast Learner achievement
        if len(sessions) >= 10:
            recent_sessions = [s for s in sessions if _parse_created_at(s.get('created_at'))]
            recent_10 = sorted(recent_sessions, key=lambda x: _parse_created_at(x.get('created_at')), reverse=True)[:10]
            if len(recent_10) >= 2:
                first_dt = _parse_created_at(recent_10[0].get('created_at'))
                last_dt = _parse_created_at(recent_10[-1].get('created_at'))
                time_span = (first_dt - last_dt).total_seconds() / 3600 if first_dt and last_dt else 0
                if time_span > 0 and time_span <= 1:
                    achievements.append({
                        'id': 'fast_learner',
                        'icon': 'speed',
                        'color': 'amber',
                        'title': 'Fast Learner',
                        'description': f'Completed {len(recent_10)} lessons in {int(time_span * 60)} minutes',
                        'unlocked': True
                    })
        
        # Streak Master achievement
        if streak >= 7:
            achievements.append({
                'id': 'streak_master',
                'icon': 'local_fire_department',
                'color': 'red',
                'title': 'Streak Master',
                'description': f'Maintained a {streak}-day learning streak',
                'unlocked': True
            })
        
        # Sign Language Pro achievement
        if len(all_signs) >= 50:
            achievements.append({
                'id': 'sign_pro',
                'icon': 'sign_language',
                'color': 'blue',
                'title': 'Sign Language Pro',
                'description': f'Mastered {len(all_signs)} different signs',
                'unlocked': True
            })
        
        # Accuracy Expert achievement
        if avg_accuracy >= 90:
            achievements.append({
                'id': 'accuracy_expert',
                'icon': 'target',
                'color': 'purple',
                'title': 'Accuracy Expert',
                'description': f'Achieved {int(avg_accuracy)}% average accuracy',
                'unlocked': True
            })
        
        # Community Helper achievement (placeholder for future social features)
        achievements.append({
            'id': 'community_helper',
            'icon': 'volunteer_activism',
            'color': 'pink',
            'title': 'Community Hero',
            'description': 'Active community member',
            'unlocked': False
        })
        
        # Get member since date
        member_since = '2023'
        if current_user.get('created_at'):
            if hasattr(current_user['created_at'], 'strftime'):
                member_since = current_user['created_at'].strftime('%Y')
            else:
                member_since = str(current_user['created_at'])[:4]
        
        return jsonify({
            'streak': streak,
            'signs_learned': len(all_signs),
            'signs_list': sorted(list(all_signs)),
            'isl_signs': sorted(list(isl_signs)),
            'asl_signs': sorted(list(asl_signs)),
            'accuracy': round(avg_accuracy, 1),
            'total_hours': round(total_hours, 1),
            'weekly_hours': round(weekly_hours, 1),
            'weekly_change': round(weekly_change, 1),
            'achievements': achievements,
            'total_sessions': len(sessions),
            'member_since': member_since
        }), 200
    
    except Exception as e:
        print(f"Analytics error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Analytics error: {str(e)}'}), 500

@app.route('/user/weekly-chart', methods=['GET'])
@token_required
def get_weekly_chart_data(current_user):
    """Get learning activity data for the past 7 days"""
    try:
        user_id = str(current_user['_id'])
        
        # Get sessions from last 7 days
        days_data = {}
        for i in range(7):
            date = datetime.utcnow().date() - timedelta(days=6-i)
            days_data[date] = 0
        
        embedded_sessions = current_user.get('practice_sessions')
        if isinstance(embedded_sessions, list) and embedded_sessions:
            sessions = embedded_sessions
        else:
            sessions = list(practice_sessions_collection.find({'user_id': user_id}))
        
        for session in sessions:
            created_at = _parse_created_at(session.get('created_at'))
            if created_at:
                session_date = created_at.date()
                if session_date in days_data:
                    duration = session.get('duration', 30)  # Default 30 mins if not specified
                    days_data[session_date] += duration
        
        # Convert to hours and prepare response
        chart_data = []
        day_names = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        
        for date, minutes in sorted(days_data.items()):
            chart_data.append({
                'day': day_names[date.weekday()],
                'date': date.isoformat(),
                'hours': round(minutes / 60, 1),
                'minutes': minutes
            })
        
        return jsonify({
            'chart_data': chart_data,
            'total_week_hours': round(sum(d['hours'] for d in chart_data), 1)
        }), 200
    
    except Exception as e:
        print(f"Chart data error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Chart data error: {str(e)}'}), 500

@app.route('/user/progress/chapter', methods=['POST'])
@token_required
def mark_chapter_complete(current_user):
    """Mark a chapter as completed"""
    data = request.get_json()
    
    subject_id = data.get('subject_id')
    chapter_id = data.get('chapter_id')
    
    if not subject_id or not chapter_id:
        return jsonify({'error': 'Subject ID and Chapter ID required'}), 400
    
    try:
        user_id = str(current_user['_id'])
        
        # Chapter counts for progress calculation
        chapter_counts = {
            'maths': 8,  # Total chapters in maths
            'science': 6  # Total chapters in science
        }
        
        # Get or create user progress
        progress_data = db['user_progress'].find_one({'user_id': user_id})
        
        if not progress_data:
            progress_data = {
                'user_id': user_id,
                'subjects': {
                    'maths': {'completed_chapters': [], 'progress_percentage': 0},
                    'science': {'completed_chapters': [], 'progress_percentage': 0}
                },
                'created_at': datetime.utcnow(),
                'updated_at': datetime.utcnow()
            }
        
        # Add chapter to completed list if not already there
        if subject_id not in progress_data['subjects']:
            progress_data['subjects'][subject_id] = {'completed_chapters': [], 'progress_percentage': 0}
        
        completed_chapters = progress_data['subjects'][subject_id]['completed_chapters']
        if chapter_id not in completed_chapters:
            completed_chapters.append(chapter_id)
        
        # Calculate progress percentage
        total_chapters = chapter_counts.get(subject_id, 1)
        progress_percentage = round((len(completed_chapters) / total_chapters) * 100)
        progress_data['subjects'][subject_id]['progress_percentage'] = progress_percentage
        progress_data['updated_at'] = datetime.utcnow()
        
        # Update database
        db['user_progress'].update_one(
            {'user_id': user_id},
            {'$set': progress_data},
            upsert=True
        )
        
        # Log analytics
        analytics_event = AnalyticsEvent(
            user_id=user_id,
            event_type='chapter_completed',
            event_data={
                'subject_id': subject_id,
                'chapter_id': chapter_id,
                'progress_percentage': progress_percentage,
                'completed_chapters': len(completed_chapters)
            }
        )
        analytics_events_collection.insert_one(analytics_event.to_dict())
        
        return jsonify({
            'message': 'Chapter marked as completed',
            'subject_progress': progress_percentage,
            'completed_chapters': len(completed_chapters),
            'total_chapters': total_chapters
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Progress update error: {str(e)}'}), 500

# ==================== ASL VIDEO DICTIONARY ROUTES ====================

# Load ASL video mapping
import json

ASL_VIDEO_MAPPING = {}
try:
    with open(os.path.join(os.path.dirname(__file__), 'asl_video_mapping.json'), 'r') as f:
        ASL_VIDEO_MAPPING = json.load(f)
except Exception as e:
    print(f"Warning: Could not load ASL video mapping: {e}")

# Helper function to generate video URL
def get_video_url(video_id):
    """Generate video URL - uses Cloudinary for all environments"""
    try:
        url = cloudinary.CloudinaryVideo(f'asl_videos/{video_id}').build_url(
            resource_type='video',
            format='mp4',
            quality='auto',
            fetch_format='auto'
        )
        return url
    except Exception as e:
        print(f"Error generating Cloudinary URL: {e}")
        return f"https://res.cloudinary.com/donbtthvf/video/upload/asl_videos/{video_id}.mp4"

# Serve ASL videos
@app.route('/asl/videos/<video_id>', methods=['GET'])
def serve_asl_video(video_id):
    """Serve ASL video files locally from frontend/videos folder (development only)"""
    try:
        # Path to videos folder in frontend
        videos_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'frontend', 'videos')
        return send_from_directory(videos_path, f'{video_id}.mp4')
    except Exception as e:
        print(f"Error serving video {video_id}: {e}")
        return jsonify({'error': f'Video not found: {str(e)}'}), 404

@app.route('/asl/dictionary/search', methods=['GET'])
def search_asl_dictionary():
    """Search for ASL signs by word or letter"""
    query = request.args.get('q', '').lower().strip()
    category = request.args.get('category', 'all')  # all, alphabet, numbers, words, animals, etc.
    
    if not query:
        return jsonify({'error': 'Search query required'}), 400
    
    results = []
    
    # Search in different categories
    search_categories = [category] if category != 'all' else ASL_VIDEO_MAPPING.keys()
    
    for cat in search_categories:
        if cat in ASL_VIDEO_MAPPING:
            cat_data = ASL_VIDEO_MAPPING[cat]
            
            for word, video_id in cat_data.items():
                if query in word.lower():
                    results.append({
                        'word': word,
                        'category': cat,
                        'video_id': video_id,
                        'video_url': get_video_url(video_id)
                    })
    
    return jsonify({
        'query': query,
        'results': results,
        'count': len(results)
    }), 200

@app.route('/asl/dictionary/word/<word>', methods=['GET'])
def get_asl_word(word):
    """Get ASL video for a specific word"""
    word = word.lower().strip()
    
    # Search through all categories
    for category, words in ASL_VIDEO_MAPPING.items():
        if word in words:
            video_id = words[word]
            return jsonify({
                'word': word,
                'category': category,
                'video_id': video_id,
                'video_url': get_video_url(video_id),
                'found': True
            }), 200
    
    return jsonify({
        'word': word,
        'found': False,
        'message': 'No ASL video found for this word'
    }), 404

@app.route('/asl/dictionary/letter/<letter>', methods=['GET'])
def get_asl_letter(letter):
    """Get ASL video for a specific letter or number"""
    letter = letter.upper().strip()
    
    # Check alphabet
    if letter in ASL_VIDEO_MAPPING.get('alphabet', {}):
        video_id = ASL_VIDEO_MAPPING['alphabet'][letter]
        return jsonify({
            'character': letter,
            'type': 'letter',
            'video_id': video_id,
            'video_url': get_video_url(video_id),
            'found': True
        }), 200
    
    # Check numbers
    if letter in ASL_VIDEO_MAPPING.get('numbers', {}):
        video_id = ASL_VIDEO_MAPPING['numbers'][letter]
        return jsonify({
            'character': letter,
            'type': 'number',
            'video_id': video_id,
            'video_url': get_video_url(video_id),
            'found': True
        }), 200
    
    return jsonify({
        'character': letter,
        'found': False,
        'message': 'No ASL video found for this character'
    }), 404

@app.route('/asl/dictionary/categories', methods=['GET'])
def get_asl_categories():
    """Get all available ASL categories"""
    categories = []
    
    for category, words in ASL_VIDEO_MAPPING.items():
        categories.append({
            'name': category,
            'display_name': category.replace('_', ' ').title(),
            'count': len(words),
            'preview': list(words.keys())[:5]  # First 5 words as preview
        })
    
    return jsonify({
        'categories': categories,
        'total_categories': len(categories),
        'total_videos': sum(len(words) for words in ASL_VIDEO_MAPPING.values())
    }), 200

@app.route('/asl/dictionary/category/<category_name>', methods=['GET'])
def get_asl_category(category_name):
    """Get all words in a specific category"""
    if category_name not in ASL_VIDEO_MAPPING:
        return jsonify({'error': 'Category not found'}), 404
    
    words = ASL_VIDEO_MAPPING[category_name]
    word_list = []
    
    for word, video_id in words.items():
        word_list.append({
            'word': word,
            'video_id': video_id,
            'video_url': get_video_url(video_id)
        })
    
    return jsonify({
        'category': category_name,
        'display_name': category_name.replace('_', ' ').title(),
        'words': word_list,
        'count': len(word_list)
    }), 200

@app.route('/asl/dictionary/spell/<text>', methods=['GET'])
def spell_text_asl(text):
    """Get ASL videos to spell out text letter by letter"""
    text = text.upper().strip()
    
    letters = []
    not_found = []
    
    for char in text:
        if char == ' ':
            letters.append({
                'character': ' ',
                'type': 'space',
                'video_id': None,
                'video_url': None
            })
        elif char in ASL_VIDEO_MAPPING.get('alphabet', {}):
            video_id = ASL_VIDEO_MAPPING['alphabet'][char]
            letters.append({
                'character': char,
                'type': 'letter',
                'video_id': video_id,
                'video_url': get_video_url(video_id)
            })
        elif char in ASL_VIDEO_MAPPING.get('numbers', {}):
            video_id = ASL_VIDEO_MAPPING['numbers'][char]
            letters.append({
                'character': char,
                'type': 'number',
                'video_id': video_id,
                'video_url': get_video_url(video_id)
            })
        else:
            not_found.append(char)
    
    return jsonify({
        'text': text,
        'letters': letters,
        'not_found': not_found,
        'total_characters': len(text),
        'found_count': len(letters)
    }), 200

@app.route('/asl/dictionary/all', methods=['GET'])
def get_all_asl_words():
    """Get complete ASL dictionary"""
    limit = request.args.get('limit', type=int, default=50)
    offset = request.args.get('offset', type=int, default=0)
    
    all_words = []
    
    for category, words in ASL_VIDEO_MAPPING.items():
        for word, video_id in words.items():
            all_words.append({
                'word': word,
                'category': category,
                'video_id': video_id,
                'video_url': get_video_url(video_id)
            })
    
    # Sort alphabetically
    all_words.sort(key=lambda x: x['word'])
    
    # Pagination
    paginated_words = all_words[offset:offset + limit]
    
    return jsonify({
        'words': paginated_words,
        'total': len(all_words),
        'limit': limit,
        'offset': offset,
        'has_more': offset + limit < len(all_words)
    }), 200

# ==================== END ASL VIDEO DICTIONARY ROUTES ====================

if __name__ == '__main__':
    print("Starting Flask app with Swagger documentation...")
    print("Swagger UI available at: http://localhost:5002/docs/")
    print("API Base URL: http://localhost:5002/")
    print(f"MongoDB URI: {MONGO_URI.split('@')[1] if '@' in MONGO_URI else 'local'}")
    print("\nAPI Endpoints Summary:")
    print("1. Authentication & User Management: 4 APIs")
    print("2. Alphabet & Numeracy Learning: 3 APIs")
    print("3. Vocabulary & Sentence Builder: 3 APIs")
    print("4. STEM Learning: 3 APIs")
    print("5. English <-> ISL Converter: 3 APIs")
    print("6. Learning Analytics Dashboard: 3 APIs")
    print("7. Utility & System: 2 APIs")
    print("8. ASL Video Dictionary: 9 NEW APIs")
    print("\nTotal: 30 APIs Ready!")
    print("\n" + "="*50)
    app.run(debug=True, port=5002, host='0.0.0.0')