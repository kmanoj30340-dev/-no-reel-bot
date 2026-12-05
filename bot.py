import os
import random
import subprocess
import time
from instagrapi import Client

SESSION_FILE = "session.json"


def create_no_reel():
    duration = round(random.uniform(4.5, 6.5), 2)
    dx = random.randint(-3, 3)
    dy = random.randint(-3, 3)
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

    vf = (
        f"drawtext=fontfile={font}:text='No Reel':"
        f"fontcolor=white:fontsize=34:"
        f"x=(w-text_w)/2+{dx}:y=(h-text_h)/2+{dy}"
    )

    subprocess.run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"color=c=black:s=1080x1920:r=30:d={duration}",
        "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={duration}",
        "-vf", vf,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        "-shortest", "no_reel.mp4"
    ], check=True)

    subprocess.run([
        "ffmpeg", "-y", "-i", "no_reel.mp4",
        "-vframes", "1", "thumb.jpg"
    ], check=True)


def main():
    create_no_reel()

    cl = Client()
    username = os.environ["IG_USERNAME"]
    password = os.environ["IG_PASSWORD"]

    if os.path.exists(SESSION_FILE):
        print("Saved session mila, load kar raha hoon...")
        cl.load_settings(SESSION_FILE)

    cl.login(username, password)
    cl.dump_settings(SESSION_FILE)

    caption = "No caption\n\n#nohashtag" if random.random() < 0.25 else "No caption"

    media = cl.clip_upload("no_reel.mp4", caption=caption, thumbnail="thumb.jpg")
    print("Reel Uploaded! ID:", media.id)

    time.sleep(5)
    cl.media_comment(media.id, "No comment")
    print("Auto-commented: No comment")


if __name__ == "__main__":
    main()
