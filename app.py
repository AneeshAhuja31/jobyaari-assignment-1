from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import re
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage
from langchain_core.messages import SystemMessage, HumanMessage
from fastapi import FastAPI,Request
from moviepy.editor import *
from PIL import Image, ImageDraw, ImageFont
import numpy as np, uuid, os
from fastapi.responses import FileResponse
import json
from langchain_tavily import TavilySearch
import os
import uuid
from instagrapi import Client
import re
from shorts_generator import YouTubeShortsGenerator
from dotenv import load_dotenv
load_dotenv(override=True)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# web_search_tool = TavilySearch(api_key=TAVILY_API_KEY,max_results=3)
llm = ChatGroq(model="llama-3.1-8b-instant", api_key=GROQ_API_KEY)

app = FastAPI()
service = Service(ChromeDriverManager().install())

def get_system_prompt():
    return """You are a classifier. Categorize each of these job-related trends into one of:
    Admit Card
    Job Notification
    Result
    Not Relevant
    Return output in JSON as:
    [
        {
            "trend": "trend_here", 
            "category": "category_here"
        }
    ]
    DO NOT DEVIATE FROM THIS OUTPUT
    """

def get_prompt_for_script():
    return """You are a script writer you will be given a trend and a category.
            You must create a short 2-3 line script for the given trend and category."""

@app.get("/get-info")
def get_info():
    driver = webdriver.Chrome(service=service)

    driver.get("https://trends.google.com/trending?geo=IN&category=9")
 
    WebDriverWait(driver, 20).until(
        EC.presence_of_all_elements_located((By.CLASS_NAME, "mZ3RIc"))
    )

    divs = driver.find_elements(By.CLASS_NAME, "mZ3RIc")
    elements_list = [div.get_attribute("outerHTML") for div in divs]

    cleaned_list = [re.sub(r'<.*?>', '', item) for item in elements_list]
    print(cleaned_list)
    driver.quit()
    
    return {"data":cleaned_list}


def flatten_nested_dict(d):
    result = []
    def helper(node):
        if isinstance(node, dict):
            for k, v in node.items():
                result.append(k)
                helper(v)
        elif isinstance(node, str) and node:
            result.append(node)
    helper(d)
    return result


@app.post("/get-classification")
async def get_classification(request: Request):
    data = await request.json()
    print("Raw data:", data)
    if isinstance(data, dict):
        data = flatten_nested_dict(data)
    print("Flattened list:", data)
    data = "\n".join(data)
    print("////////////")
    print(data)
    system_prompt = get_system_prompt()
    response = llm.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=data)
    ])
    matches = re.findall(r"\[\s*{[\s\S]*?}\s*\]", response.content)
    if matches:
        try:
            result = json.loads(matches[-1])
        except Exception:
            result = {"error": "Could not parse extracted JSON", "raw": matches[-1]}
    else:
        result = {"error": "No JSON array found in response", "raw": response.content}
    return result

@app.post("/upload-instagram-post")
async def upload_instagram_post(request: Request):
    try:
        data = await request.json()
        trend = data.get("trend", "")
        category = data.get("category", "General")

        user_prompt = f"The trend is: {trend}, and its category is: {category}."
        prompt = get_prompt_for_script()
        response = llm.invoke([SystemMessage(content=prompt), HumanMessage(content=user_prompt)])
        script = response.content.strip()

        caption = f"{trend} | Latest {category} updates"
        hashtags = f"#{category.replace(' ', '')} #jobs #updates #careers #jobalerts #government #sarkari"
        full_caption = f"{caption}\n\n{script}\n\n{hashtags}"

        os.makedirs("posts", exist_ok=True)
        W, H = 1080, 1080
        img = Image.new("RGB", (W, H), color="#1a1a1a")  # Dark background
        draw = ImageDraw.Draw(img)

        try:
            title_font = ImageFont.truetype("arial.ttf", 52)
            script_font = ImageFont.truetype("arial.ttf", 36)
            category_font = ImageFont.truetype("arial.ttf", 28)
        except:
            title_font = ImageFont.load_default()
            script_font = ImageFont.load_default()
            category_font = ImageFont.load_default()

        category_y = 100
        category_text = category.upper()
        category_bbox = draw.textbbox((0, 0), category_text, font=category_font)
        category_width = category_bbox[2] - category_bbox[0]
        
        draw.rounded_rectangle(
            [(W//2 - category_width//2 - 20, category_y - 10), 
             (W//2 + category_width//2 + 20, category_y + 40)],
            radius=15,
            fill="#FF6B35"  
        )
        
        draw.text((W//2 - category_width//2, category_y), category_text, 
                 font=category_font, fill="white", anchor="la")

        title_words = trend.split()
        title_lines = []
        current_line = ""
        
        for word in title_words:
            test_line = current_line + " " + word if current_line else word
            bbox = draw.textbbox((0, 0), test_line, font=title_font)
            if bbox[2] - bbox[0] < W - 100:
                current_line = test_line
            else:
                if current_line:
                    title_lines.append(current_line)
                current_line = word
        if current_line:
            title_lines.append(current_line)

        title_y = 250
        for line in title_lines:
            bbox = draw.textbbox((0, 0), line, font=title_font)
            line_width = bbox[2] - bbox[0]
            draw.text((W//2 - line_width//2, title_y), line, 
                     font=title_font, fill="white")
            title_y += 70

        script_words = script.split()
        script_lines = []
        current_line = ""
        
        for word in script_words:
            test_line = current_line + " " + word if current_line else word
            bbox = draw.textbbox((0, 0), test_line, font=script_font)
            if bbox[2] - bbox[0] < W - 100:
                current_line = test_line
            else:
                if current_line:
                    script_lines.append(current_line)
                current_line = word
        if current_line:
            script_lines.append(current_line)

        script_y = title_y + 50
        for line in script_lines:
            bbox = draw.textbbox((0, 0), line, font=script_font)
            line_width = bbox[2] - bbox[0]
            draw.text((W//2 - line_width//2, script_y), line, 
                     font=script_font, fill="#E0E0E0")
            script_y += 50

        brand_text = "Follow for Job Updates!"
        bbox = draw.textbbox((0, 0), brand_text, font=category_font)
        brand_width = bbox[2] - bbox[0]
        draw.text((W//2 - brand_width//2, H - 100), brand_text, 
                 font=category_font, fill="#FFD700")

        file_path = f"posts/post_{uuid.uuid4().hex}.jpg"
        img.save(file_path, "JPEG", quality=95)

        try:
            username = os.getenv("INSTAGRAM_USERNAME") or os.getenv("USERNAME")
            password = os.getenv("INSTAGRAM_PASSWORD") or os.getenv("PASSWORD")
            
            if not username or not password:
                return {
                    "status": "error",
                    "message": "Instagram credentials not found in environment variables",
                    "image_created": file_path,
                    "caption": full_caption
                }

            cl = Client()
            
            session_file = "instagram_session.json"
            if os.path.exists(session_file):
                try:
                    cl.load_settings(session_file)
                    cl.login(username, password)
                    print("Logged in using existing session")
                except Exception as e:
                    print(f"Session login failed: {e}")
                    os.remove(session_file)
                    raise e
            else:
                cl.login(username, password)
                cl.dump_settings(session_file)
                print("New session created and saved")

            import time
            time.sleep(2)

            media = cl.photo_upload(
                path=file_path,
                caption=full_caption
            )

            post_link = f"https://www.instagram.com/p/{media.code}/"

            return {
                "status": "success",
                "media_id": media.dict().get("pk"),
                "caption": caption,
                "hashtags": hashtags,
                "post_link": post_link,
                "image_path": file_path
            }

        except Exception as instagram_error:
            return {
                "status": "partial_success",
                "message": f"Image created successfully but Instagram upload failed: {str(instagram_error)}",
                "image_created": file_path,
                "caption": full_caption,
                "instagram_error": str(instagram_error),
                "suggestion": "Try changing your IP address or wait before attempting again. You can manually upload the created image."
            }

    except Exception as e:
        return {
            "status": "error", 
            "message": f"Failed to create post: {str(e)}"
        }
        
def get_blog_content_prompt():
    return """
You must return blog content for a provided trend and topic, the content must be of only 2-3 lines. Do not add any explanatory text only the final blog text.
"""
@app.get("/create-blog-content")
async def create_blog_content(request:Request):
    prompt= get_blog_content_prompt()
    data = await request.json()
    trend = data.get("trend", "")
    category = data.get("category","")
    user_prompt = f"The trend is: {trend}, and its category is: {category}."
    response = llm.invoke([SystemMessage(content=prompt), HumanMessage(content=user_prompt)])
    blog_content = response.content.strip()
    return {
        "trend":trend,
        "category":category,
        "content":blog_content
    }
    
from manim import *
import subprocess
import shutil
from pathlib import Path
from manim import config, tempconfig

class SimpleJobScene(Scene):
    def __init__(self, trend, category, script, **kwargs):
        super().__init__(**kwargs)
        self.trend = trend
        self.category = category
        self.script = script

    def construct(self):
        self.camera.frame_width = 7
        self.camera.frame_height = 20
        
        colors = {
            "Admit Card": BLUE,
            "Job Notification": GREEN,
            "Result": RED,
            "Not Relevant": GRAY
        }
        bg_color = colors.get(self.category, GRAY)
        
        bg = Rectangle(
            width=self.camera.frame_width + 1,
            height=self.camera.frame_height + 1,
            fill_color=bg_color,
            fill_opacity=1,
            stroke_width=0
        )
        self.add(bg)
        
        category_text = Text(
            self.category.upper(),
            font_size=36,
            color=WHITE,
            weight=BOLD,
            font="Arial"  
        )
        category_text.move_to(UP * 8)  
        
        
        words = self.script.split()
        lines = []
        current_line = ""
        max_chars_per_line = 15  
        
        for word in words:
            if len(current_line + " " + word) <= max_chars_per_line:
                current_line = current_line + " " + word if current_line else word
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        
        if current_line:
            lines.append(current_line)
        
        main_text_content = "\n".join(lines)
        
        main_text = Text(
            main_text_content,
            font_size=32,  
            color=WHITE,
            weight=BOLD,
            line_spacing=1.5,  
            font="Arial" 
        )
        main_text.move_to(ORIGIN)
        
        cta_text = Text(
            "Follow for Updates!",
            font_size=28,  
            color=YELLOW,
            weight=BOLD,
            font="Arial"
        )
        cta_text.move_to(DOWN * 8)  
        
        
        self.play(Write(category_text), run_time=3)
        
        self.play(Write(main_text), run_time=5)
        
        self.play(Write(cta_text), run_time=3)
        
        self.play(
            main_text.animate.scale(1.1), 
            cta_text.animate.scale(1.1),
            rate_func=there_and_back,
            run_time=2
        )
        
        self.wait(2)

def generate_simple_manim_video(trend, category, script):
    """Generate a simple 10-second video with proper YouTube Shorts dimensions"""
    try:
        scene_name = f"SimpleJobScene_{uuid.uuid4().hex[:8]}"
        
        output_dir = "simple_videos"
        os.makedirs(output_dir, exist_ok=True)
        final_output = os.path.join(output_dir, f"job_video_{uuid.uuid4().hex[:8]}.mp4")
        
        with tempconfig({
            "pixel_height": 2400,  
            "pixel_width": 840,   
            "frame_rate": 30,
            "quality": "medium_quality",
            "output_file": scene_name,
            "disable_caching": True,
            "write_to_movie": True,
            "media_dir": "media",
            "verbosity": "INFO"
        }):
            scene = SimpleJobScene(trend, category, script)
            scene.render()
            
            possible_locations = [
                f"media/videos/1920p30/{scene_name}.mp4",
                f"media/videos/1080p30/{scene_name}.mp4",
                f"media/videos/720p30/{scene_name}.mp4",
                f"media/videos/{scene_name}.mp4",
            ]
            
            rendered_file = None
            for location in possible_locations:
                if os.path.exists(location):
                    rendered_file = location
                    break
            
            if rendered_file:
                shutil.copy2(rendered_file, final_output)
                print(f"Video successfully created: {final_output}")
                return final_output
            else:
                print("Manim didn't create final file, trying manual combination...")
                return manual_video_combination(scene_name, final_output)
                
    except Exception as e:
        print(f"Manim rendering failed: {e}")
        return manual_video_combination(scene_name if 'scene_name' in locals() else "SimpleJobScene", final_output if 'final_output' in locals() else f"simple_videos/fallback_{uuid.uuid4().hex[:8]}.mp4")

def manual_video_combination(scene_name, output_file):
    """Manually combine partial video files using FFmpeg"""
    try:
        partial_base = Path("media/videos/1920p30/partial_movie_files")
        if not partial_base.exists():
            partial_base = Path("media/videos/1080p30/partial_movie_files")
        
        if not partial_base.exists():
            raise Exception("No partial movie files directory found")
        
        scene_dir = None
        for dir_path in partial_base.iterdir():
            if dir_path.is_dir() and (scene_name in dir_path.name or "SimpleJobScene" in dir_path.name):
                scene_dir = dir_path
                break
        
        if not scene_dir:
            directories = [d for d in partial_base.iterdir() if d.is_dir()]
            if directories:
                scene_dir = max(directories, key=lambda d: d.stat().st_mtime)
            else:
                raise Exception("No scene directory found in partial movie files")
        
        print(f"Using partial files from: {scene_dir}")
        
        mp4_files = list(scene_dir.glob("*.mp4"))
        if not mp4_files:
            raise Exception(f"No MP4 files found in {scene_dir}")
        
        def extract_sequence_number(filepath):
            import re
            numbers = re.findall(r'(\d+)', filepath.name)
            return int(numbers[-1]) if numbers else 0
        
        mp4_files.sort(key=extract_sequence_number)
        print(f"Found {len(mp4_files)} partial video files")
        
        concat_file = scene_dir / "file_list.txt"
        with open(concat_file, 'w', encoding='utf-8') as f:
            for mp4_file in mp4_files:
                abs_path = mp4_file.absolute().as_posix()
                f.write(f"file '{abs_path}'\n")
        
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        ffmpeg_cmd = [
            "ffmpeg", "-y",  # -y to overwrite output file
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_file),
            "-c", "copy",  # Copy streams without re-encoding
            "-avoid_negative_ts", "make_zero",
            output_file
        ]
        
        print(f"Running FFmpeg command: {' '.join(ffmpeg_cmd)}")
        
        result = subprocess.run(
            ffmpeg_cmd,
            capture_output=True,
            text=True,
            timeout=60  
        )
        
        if result.returncode == 0:
            if os.path.exists(output_file) and os.path.getsize(output_file) > 0:
                print(f"Successfully combined video: {output_file}")
                return output_file
            else:
                raise Exception("FFmpeg completed but output file is empty or missing")
        else:
            raise Exception(f"FFmpeg failed: {result.stderr}")
            
    except subprocess.TimeoutExpired:
        raise Exception("FFmpeg process timed out")
    except Exception as e:
        print(f"Manual combination failed: {e}")
        return get_largest_partial_file(scene_dir if 'scene_dir' in locals() else None, output_file)
    finally:
        if 'concat_file' in locals() and concat_file.exists():
            try:
                concat_file.unlink()
            except:
                pass

def get_largest_partial_file(scene_dir, output_file):
    """Last resort: copy the largest partial file as the output"""
    try:
        if not scene_dir or not scene_dir.exists():
            partial_base = Path("media/videos/1920p30/partial_movie_files")
            if partial_base.exists():
                all_mp4s = list(partial_base.rglob("*.mp4"))
                if all_mp4s:
                    largest_file = max(all_mp4s, key=lambda f: f.stat().st_size)
                    shutil.copy2(largest_file, output_file)
                    print(f"Used largest partial file as output: {output_file}")
                    return output_file
        else:
            mp4_files = list(scene_dir.glob("*.mp4"))
            if mp4_files:
                largest_file = max(mp4_files, key=lambda f: f.stat().st_size)
                shutil.copy2(largest_file, output_file)
                print(f"Used largest partial file as output: {output_file}")
                return output_file
        
        raise Exception("No partial files found to use as fallback")
        
    except Exception as e:
        print(f"Fallback method also failed: {e}")
        return None

@app.post("/generate-simple-video")
async def generate_simple_video(request: Request):
    """Generate a simple 10-second job update video"""
    data = await request.json()
    trend = data.get("trend", "Job Update")
    category = data.get("category", "General")
    
    user_prompt = f"""Create an informative 3-4 line script for a YouTube Short about: {trend}
    Category: {category}
    
    The script should be:
    - Clear and informative
    - Include key details like dates, eligibility, or important updates
    - End with a call-to-action
    - Keep each line under 30 characters for video display
    IMPORTANT: Only add the actual script in it not anything else. 
    Example format:
    "SSC CGL Result 2024 Released
    Check your scores now
    Final merit list on official site
    Apply for next phase today!"
    """
    response = llm.invoke([SystemMessage(content=get_prompt_for_script()), HumanMessage(content=user_prompt)])
    script = response.content.strip()
    
    print(f"Generating video for: {trend} | {category}")
    print(f"Script: {script}")
    
    video_path = generate_simple_manim_video(trend, category, script)
    
    if video_path and os.path.exists(video_path):
        metadata = {
            "title": f"{trend} - {category}",
            "script": script,
            "duration": 15,  # Updated to 15 seconds
            "format": "vertical_840x2400",  # Updated to new stretched dimensions
            "category": category,
            "trend": trend
        }
        
        print(f"Video generated successfully: {video_path}")
        
        return FileResponse(
            video_path,
            media_type="video/mp4",
            filename=f"{category.lower().replace(' ', '_')}_update.mp4",
            headers={"X-Metadata": json.dumps(metadata)}
        )
    else:
        print("Video generation failed completely")
        return {"error": "Video generation failed. Please check FFmpeg installation and try again."}