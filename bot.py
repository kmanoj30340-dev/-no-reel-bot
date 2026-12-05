import os
import random
import subprocess
import time
import requests

IG_USER_ID = os.environ["IG_USER_ID"].strip()
ACCESS_TOKEN = os.environ["IG_ACCESS_TOKEN"].strip()
GRAPH_URL = "https://graph.facebook.com/v25.0"


def create_no_reel(output_path="no_reel.mp4"):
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
        "-shortest", output_path
    ], check=True)
    return output_path


def main():
    video_path = create_no_reel()
    caption = "No caption\n\n#nohashtag" if random.random() < 0.25 else "No caption"

    # 1. Init resumable upload container
    init_res = requests.post(
        f"{GRAPH_URL}/{IG_USER_ID}/media",
        data={
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": caption,
            "share_to_feed": "true",
            "access_token": ACCESS_TOKEN,
        },
        timeout=30,
    ).json()
    print("Init:", init_res)
    if "id" not in init_res or "uri" not in init_res:
        raise RuntimeError(f"Container init failed: {init_res}")

    container_id = init_res["id"]
    upload_uri = init_res["uri"]

    # 2. Upload MP4 bytes directly to Meta
    file_size = os.path.getsize(video_path)
    with open(video_path, "rb") as f:
        up_res = requests.post(
            upload_uri,
            headers={
                "Authorization": f"OAuth {ACCESS_TOKEN}",
                "offset": "0",
                "file_size": str(file_size),
            },
            data=f,
            timeout=120,
        )
    print("Upload:", up_res.status_code, up_res.text)
    up_res.raise_for_status()

    # 3. Wait for processing
    for _ in range(30):
        st = requests.get(
            f"{GRAPH_URL}/{container_id}",
            params={"fields": "status_code", "access_token": ACCESS_TOKEN},
            timeout=20,
        ).json()
        code = st.get("status_code")
        print("Status:", code)
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Processing failed: {st}")
        time.sleep(5)
    else:
        raise TimeoutError("Processing timed out")

    # 4. Publish Reel
    pub = requests.post(
        f"{GRAPH_URL}/{IG_USER_ID}/media_publish",
        data={"creation_id": container_id, "access_token": ACCESS_TOKEN},
        timeout=30,
    ).json()
    print("Published:", pub)
    if "id" not in pub:
        raise RuntimeError(f"Publish failed: {pub}")

    # 5. Auto-comment "No comment"
    time.sleep(4)
    cmt = requests.post(
        f"{GRAPH_URL}/{pub['id']}/comments",
        data={"message": "No comment", "access_token": ACCESS_TOKEN},
        timeout=20,
    ).json()
    print("Comment:", cmt)


if __name__ == "__main__":
    main()
