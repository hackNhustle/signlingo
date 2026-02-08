# ASL Dictionary Deployment Guide

## For Development (Local Videos)
1. Keep `FLASK_ENV=development` (default)
2. Videos are served from `/frontend/videos/` folder
3. No Cloudinary credentials needed for development

## For Production Deployment (Cloudinary)

### 1. Upload Videos to Cloudinary
Upload your ASL video files to Cloudinary under the folder `asl_videos/`:
- Recommended: Use 1000 videos under 100MB total
- Video format: MP4 (H.264)
- Naming: Use the video IDs from `asl_video_mapping.json` as filenames
  - Example: `65040.mp4`, `65043.mp4`, etc.

### 2. Set Environment Variable
```bash
export FLASK_ENV=production
```

Or in your `.env` file:
```
FLASK_ENV=production
CLOUDINARY_CLOUD_NAME=donbtthvf
CLOUDINARY_API_KEY=your_api_key
CLOUDINARY_API_SECRET=your_api_secret
```

### 3. Deploy
When `FLASK_ENV=production`:
- Backend returns Cloudinary URLs directly
- Frontend uses Cloudinary URLs for video playback
- No local video files needed on the server

### 4. Cloudinary URL Format
Videos will be served as:
```
https://res.cloudinary.com/donbtthvf/video/upload/f_auto,q_auto/v1/asl_videos/{video_id}.mp4
```

## Environment Variables for Production

```env
FLASK_ENV=production
CLOUDINARY_CLOUD_NAME=donbtthvf
CLOUDINARY_API_KEY=788746597461992
CLOUDINARY_API_SECRET=5JNheSh-W_dytkxmeBRICisTSNE
```

## Quick Start for Production

1. Upload 1000 sample videos to Cloudinary
2. Set `FLASK_ENV=production`
3. Deploy backend and frontend
4. Videos will load from Cloudinary automatically
