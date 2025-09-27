from moviepy.editor import *
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
import uuid
import os
import json
import textwrap
from datetime import datetime
import requests
from io import BytesIO

class YouTubeShortsGenerator:
    def __init__(self):
        self.W, self.H = 1080, 1920  # YouTube Shorts dimensions
        self.fps = 30
        self.duration = 15  # 15 seconds for better engagement
        
        # Color schemes for different categories
        self.color_schemes = {
            "Admit Card": {
                "bg_gradient": [(0, 123, 255), (0, 86, 179)],  # Blue gradient
                "accent": (255, 193, 7),  # Yellow accent
                "text": (255, 255, 255)
            },
            "Job Notification": {
                "bg_gradient": [(40, 167, 69), (25, 135, 84)],  # Green gradient
                "accent": (255, 255, 255),
                "text": (255, 255, 255)
            },
            "Result": {
                "bg_gradient": [(220, 53, 69), (179, 42, 58)],  # Red gradient
                "accent": (255, 255, 255),
                "text": (255, 255, 255)
            },
            "Not Relevant": {
                "bg_gradient": [(108, 117, 125), (73, 80, 87)],  # Gray gradient
                "accent": (255, 255, 255),
                "text": (255, 255, 255)
            }
        }
        
    def create_gradient_background(self, color1, color2):
        """Create a gradient background"""
        img = Image.new("RGB", (self.W, self.H))
        pixels = img.load()
        
        for y in range(self.H):
            # Linear interpolation between colors
            ratio = y / self.H
            r = int(color1[0] * (1 - ratio) + color2[0] * ratio)
            g = int(color1[1] * (1 - ratio) + color2[1] * ratio)
            b = int(color1[2] * (1 - ratio) + color2[2] * ratio)
            
            for x in range(self.W):
                pixels[x, y] = (r, g, b)
                
        return img
    
    def add_animated_elements(self, base_img, frame_num, total_frames, category):
        """Add animated elements to make the video more engaging"""
        img = base_img.copy()
        draw = ImageDraw.Draw(img)
        
        # Animation progress (0 to 1)
        progress = frame_num / total_frames
        
        # Pulsing effect for category badge
        pulse = abs(np.sin(progress * 8 * np.pi)) * 30 + 20
        
        # Category badge with animation
        badge_y = 150 + int(pulse * 2)
        badge_width = 300 + int(pulse)
        badge_height = 80
        badge_x = (self.W - badge_width) // 2
        
        # Draw badge background with rounded corners
        draw.rounded_rectangle(
            [badge_x, badge_y, badge_x + badge_width, badge_y + badge_height],
            radius=20,
            fill=self.color_schemes[category]["accent"],
            outline=(255, 255, 255, 180),
            width=3
        )
        
        # Add category text
        try:
            badge_font = ImageFont.truetype("arial.ttf", 32)
        except:
            badge_font = ImageFont.load_default()
            
        badge_text = category.upper()
        bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
        text_width = bbox[2] - bbox[0]
        text_x = badge_x + (badge_width - text_width) // 2
        text_y = badge_y + 20
        
        draw.text((text_x, text_y), badge_text, font=badge_font, fill=(0, 0, 0))
        
        # Add decorative elements
        self.add_decorative_elements(draw, frame_num, total_frames, category)
        
        return img
    
    def add_decorative_elements(self, draw, frame_num, total_frames, category):
        """Add floating shapes and decorative elements"""
        progress = frame_num / total_frames
        
        # Floating circles
        for i in range(5):
            angle = progress * 2 * np.pi + i * np.pi / 2.5
            x = self.W // 2 + int(200 * np.cos(angle))
            y = 400 + int(50 * np.sin(angle * 2))
            size = 20 + int(10 * np.sin(progress * 4 * np.pi + i))
            
            alpha = int(100 + 50 * np.sin(progress * 6 * np.pi + i))
            color = (*self.color_schemes[category]["accent"], alpha)
            
            # Create a temporary image for alpha blending
            circle_img = Image.new("RGBA", (size*2, size*2), (0, 0, 0, 0))
            circle_draw = ImageDraw.Draw(circle_img)
            circle_draw.ellipse([0, 0, size*2, size*2], fill=color)
            
            # Paste with alpha
            draw._image.paste(circle_img, (x-size, y-size), circle_img)
    
    def create_enhanced_text_frames(self, script, category):
        """Create frames with animated text and enhanced visuals"""
        frames = []
        total_frames = self.duration * self.fps
        
        # Split script into words for word-by-word animation
        words = script.split()
        words_per_frame = len(words) / total_frames * 3  # Words appear over first 1/3 of video
        
        # Create base gradient background
        bg_colors = self.color_schemes[category]["bg_gradient"]
        base_bg = self.create_gradient_background(bg_colors[0], bg_colors[1])
        
        for frame_num in range(total_frames):
            # Start with gradient background
            frame_img = base_bg.copy()
            
            # Add animated elements
            frame_img = self.add_animated_elements(frame_img, frame_num, total_frames, category)
            
            draw = ImageDraw.Draw(frame_img)
            
            # Calculate which words to show (typewriter effect)
            words_to_show = int(min(len(words), (frame_num + 1) * words_per_frame))
            current_text = " ".join(words[:words_to_show])
            
            # Main text with better formatting
            self.add_main_text(draw, current_text, category, frame_num, total_frames)
            
            # Add timestamp
            self.add_timestamp(draw)
            
            # Add branding
            self.add_branding(draw, category)
            
            frames.append(np.array(frame_img))
            
        return frames
    
    def add_main_text(self, draw, text, category, frame_num, total_frames):
        """Add main text with better formatting and animation"""
        try:
            main_font = ImageFont.truetype("arial.ttf", 48)
            small_font = ImageFont.truetype("arial.ttf", 36)
        except:
            main_font = ImageFont.load_default()
            small_font = ImageFont.load_default()
        
        # Wrap text to fit width
        wrapped_lines = textwrap.wrap(text, width=25)
        
        # Calculate total text height
        line_height = 60
        total_text_height = len(wrapped_lines) * line_height
        start_y = (self.H - total_text_height) // 2 + 100
        
        # Add text with shadow effect
        text_color = self.color_schemes[category]["text"]
        shadow_color = (0, 0, 0, 128)
        
        for i, line in enumerate(wrapped_lines):
            # Calculate position
            bbox = draw.textbbox((0, 0), line, font=main_font)
            text_width = bbox[2] - bbox[0]
            x = (self.W - text_width) // 2
            y = start_y + i * line_height
            
            # Add shadow
            draw.text((x + 3, y + 3), line, font=main_font, fill=shadow_color)
            
            # Add main text with slight animation
            animation_offset = int(5 * np.sin(frame_num * 0.1 + i))
            draw.text((x + animation_offset, y), line, font=main_font, fill=text_color)
    
    def add_timestamp(self, draw):
        """Add current timestamp"""
        try:
            small_font = ImageFont.truetype("arial.ttf", 24)
        except:
            small_font = ImageFont.load_default()
        
        timestamp = datetime.now().strftime("Updated: %d/%m/%Y %H:%M")
        draw.text((50, self.H - 100), timestamp, font=small_font, fill=(255, 255, 255, 180))
    
    def add_branding(self, draw, category):
        """Add channel branding"""
        try:
            brand_font = ImageFont.truetype("arial.ttf", 28)
        except:
            brand_font = ImageFont.load_default()
        
        brand_text = "Job Updates Hub"
        bbox = draw.textbbox((0, 0), brand_text, font=brand_font)
        text_width = bbox[2] - bbox[0]
        
        # Add branding at the bottom
        draw.text((self.W - text_width - 50, self.H - 150), brand_text, 
                 font=brand_font, fill=(255, 255, 255))
        
        # Add call-to-action
        cta_text = "Follow for Latest Updates!"
        cta_bbox = draw.textbbox((0, 0), cta_text, font=brand_font)
        cta_width = cta_bbox[2] - cta_bbox[0]
        draw.text((self.W - cta_width - 50, self.H - 200), cta_text, 
                 font=brand_font, fill=(255, 255, 0))
    
    def add_audio_cues(self, clip):
        """Add audio cues (placeholder - requires audio files)"""
        # This is where you would add background music or sound effects
        # For now, we'll return the clip as-is
        return clip
    
    def generate_short(self, trend, category, script):
        """Generate the complete YouTube short"""
        # Create enhanced frames
        frames = self.create_enhanced_text_frames(script, category)
        
        # Create video clip
        clip = ImageSequenceClip(frames, fps=self.fps)
        
        # Add audio cues (if available)
        clip = self.add_audio_cues(clip)
        
        # Generate output filename
        safe_trend = "".join(c for c in trend if c.isalnum() or c in (' ', '-', '_')).rstrip()[:30]
        output_file = f"shorts/enhanced_{category.lower().replace(' ', '_')}_{safe_trend}_{uuid.uuid4().hex[:8]}.mp4"
        
        # Create output directory
        os.makedirs("shorts", exist_ok=True)
        
        # Write video file with optimized settings for YouTube Shorts
        clip.write_videofile(
            output_file,
            fps=self.fps,
            audio=False,
            codec='libx264',
            bitrate='8000k',
            preset='medium'
        )
        
        return output_file
    
    def generate_thumbnail(self, trend, category):
        """Generate YouTube thumbnail"""
        img = Image.new("RGB", (1280, 720))  # YouTube thumbnail dimensions
        
        # Create gradient background
        bg_colors = self.color_schemes[category]["bg_gradient"]
        
        # Create gradient
        for y in range(720):
            ratio = y / 720
            r = int(bg_colors[0][0] * (1 - ratio) + bg_colors[1][0] * ratio)
            g = int(bg_colors[0][1] * (1 - ratio) + bg_colors[1][1] * ratio)
            b = int(bg_colors[0][2] * (1 - ratio) + bg_colors[1][2] * ratio)
            
            for x in range(1280):
                img.putpixel((x, y), (r, g, b))
        
        draw = ImageDraw.Draw(img)
        
        # Add main title
        try:
            title_font = ImageFont.truetype("arial.ttf", 72)
            category_font = ImageFont.truetype("arial.ttf", 48)
        except:
            title_font = ImageFont.load_default()
            category_font = ImageFont.load_default()
        
        # Wrap title text
        title_lines = textwrap.wrap(trend, width=20)
        
        # Draw title with shadow
        y_offset = 200
        for line in title_lines:
            bbox = draw.textbbox((0, 0), line, font=title_font)
            text_width = bbox[2] - bbox[0]
            x = (1280 - text_width) // 2
            
            # Shadow
            draw.text((x + 4, y_offset + 4), line, font=title_font, fill=(0, 0, 0))
            # Main text
            draw.text((x, y_offset), line, font=title_font, fill=(255, 255, 255))
            y_offset += 80
        
        # Add category badge
        badge_text = category.upper()
        bbox = draw.textbbox((0, 0), badge_text, font=category_font)
        badge_width = bbox[2] - bbox[0] + 40
        badge_height = 60
        badge_x = (1280 - badge_width) // 2
        badge_y = 100
        
        draw.rounded_rectangle(
            [badge_x, badge_y, badge_x + badge_width, badge_y + badge_height],
            radius=15,
            fill=self.color_schemes[category]["accent"]
        )
        
        text_x = badge_x + 20
        text_y = badge_y + 10
        draw.text((text_x, text_y), badge_text, font=category_font, fill=(0, 0, 0))
        
        # Save thumbnail
        thumbnail_file = f"thumbnails/thumb_{category.lower().replace(' ', '_')}_{uuid.uuid4().hex[:8]}.jpg"
        os.makedirs("thumbnails", exist_ok=True)
        img.save(thumbnail_file, quality=95)
        
        return thumbnail_file

