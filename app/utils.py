from app import models

def get_recommended_videos(video):
    # Simple recommendation logic based on category and tags
    recommended_videos = models.Video.query.filter(
        (models.Video.category_id == video.category_id) |
        (models.Video.tags.contains(video.tags))
    ).filter(models.Video.id != video.id).limit(5).all()
    return recommended_videos
