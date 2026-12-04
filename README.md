# Youtube (learning project)

A video sharing website built with Flask while learning web development with Python. People can sign up, upload videos, watch them, like and comment, subscribe to creators and keep playlists.

This is a learning project, not a copy of any real service, and it is not ready for production use.

## Features

- Accounts: register, log in, log out, profile page and a light or dark theme.
- Upload videos (`mp4`, `avi`, `mov`, `wmv`, `mkv`), and edit or delete your own videos.
- Home feed, categories, search, trending videos and a shorts page.
- Likes, dislikes and comments on each video.
- Subscriptions with notifications.
- Playlists, watch later, watch history (with clear history) and save for offline.
- Settings page and an admin page.

## Run it

```
python -m venv venv
venv\Scripts\activate        # on macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python run.py
```

Then open http://127.0.0.1:5000.

Optional settings go in a `.env` file: `SECRET_KEY` and `DATABASE_URL`. Without them the app uses a built-in secret key and a local SQLite database.

## Project structure

```
run.py            starts the app
manage.py         database migration commands
app/
  __init__.py     app setup, settings and extensions
  models.py       User, Video, Category, Comment, Notification, Subscription,
                  Playlist, PlaylistVideo, History, Like, Dislike
  routes.py       home, search, categories, shorts, playlists, likes
  user_routes.py  register, login, profile, theme
  video_routes.py and video_upload.py   watch, upload, edit and delete videos
  subscriptions.py, history.py, trending.py, settings.py
  forms.py        forms and their validation
  templates/, static/   pages, styles and uploads
```

## Built with

Python, Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Flask-Migrate, Flask-Mail, Flask-Caching and MoviePy, with SQLite, HTML and CSS.

## Before putting it online

Set your own `SECRET_KEY`, change the admin account created in `app/__init__.py`, and turn debug mode off in `run.py`.
