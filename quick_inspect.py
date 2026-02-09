"""
TDMS to MP4 - COMPLETE VERSION WITH PROGRESS BARS
Author: Claude
Date: 2026-02-03
Purpose: Convert Porsche ADAS TDMS video files to MP4 format
"""

import numpy as np
import cv2
from nptdms import TdmsFile
from pathlib import Path
import time
from tqdm import tqdm
import sys
import threading

# ============================================================
# Animated spinner for loading phases
# ============================================================
class Spinner:
    """Shows animated spinner during long operations"""
    def __init__(self, message):
        self.message = message
        self.spinner_chars = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        self.idx = 0
        
    def spin(self):
        sys.stdout.write(f'\r{self.spinner_chars[self.idx]} {self.message}')
        sys.stdout.flush()
        self.idx = (self.idx + 1) % len(self.spinner_chars)
    
    def stop(self, final_message):
        sys.stdout.write(f'\r✓ {final_message}\n')
        sys.stdout.flush()

# ============================================================
# FAST pattern test (no data loading)
# ============================================================
def find_pattern_fast(tdms_path):
    """
    Find GROUP/CHANNEL without loading data
    """
    print(f"\n{'='*70}")
    print(f"Analyzing file structure: {tdms_path.name}")
    print('='*70)
    
    try:
        # Open file with spinner
        spinner = Spinner("Opening TDMS file...")
        for _ in range(10):
            spinner.spin()
            time.sleep(0.05)
        
        tdms = TdmsFile.read(str(tdms_path))
        spinner.stop("File opened successfully!")
        
        # Get all groups and channels (metadata only, no data)
        print("\n📋 Available structure:")
        print("-" * 70)
        
        all_channels = []
        for group in tdms.groups():
            print(f"  📁 GROUP: '{group.name}'")
            for channel in group.channels():
                channel_len = len(channel)
                print(f"    📊 CHANNEL: '{channel.name}' (length: {channel_len:,})")
                all_channels.append((group.name, channel.name, channel_len))
        
        print("-" * 70)
        
        # Common patterns to try
        patterns = [
            ("Video", "Frames"),
            ("Video", "Data"),
            ("Camera", "Frames"),
            ("Camera", "Image"),
        ]
        
        print("\n🔍 Looking for video data...")
        
        # Try common patterns with progress bar
        for group_name, channel_name in tqdm(patterns, desc="Testing patterns", bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt}'):
            try:
                if group_name in [g.name for g in tdms.groups()]:
                    group = tdms[group_name]
                    if channel_name in [c.name for c in group.channels()]:
                        channel = group[channel_name]
                        if len(channel) > 10:
                            print(f"\n✓ FOUND: GROUP='{group_name}', CHANNEL='{channel_name}'")
                            return (group_name, channel_name)
            except:
                pass
        
        # If no pattern found, use largest channel
        print("\n⚠️  No standard pattern found, using largest channel...")
        
        if all_channels:
            largest = max(all_channels, key=lambda x: x[2])
            print(f"✓ Selected: GROUP='{largest[0]}', CHANNEL='{largest[1]}' ({largest[2]:,} elements)")
            return (largest[0], largest[1])
        
        return None
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return None

# ============================================================
# Convert one file with progress bars
# ============================================================
def convert_file(tdms_path, group_name, channel_name, output_folder, fps=30):
    """Convert TDMS to MP4 with visual progress"""
    
    print(f"\n{'='*70}")
    print(f"🎬 Converting: {tdms_path.name}")
    print('='*70)
    
    start_time = time.time()
    
    try:
        # Step 1: Load TDMS file
        print("\n📂 Step 1/3: Loading TDMS file...")
        print("   (This may take 1-5 minutes for large files)")
        
        spinner = Spinner("Reading TDMS structure")
        for _ in range(20):
            spinner.spin()
            time.sleep(0.1)
        
        tdms = TdmsFile.read(str(tdms_path))
        spinner.stop("TDMS file loaded!")
        
        # Step 2: Read video data
        print(f"\n📹 Step 2/3: Reading video data...")
        print(f"   GROUP: '{group_name}' | CHANNEL: '{channel_name}'")
        
        spinner = Spinner("Loading video data into memory (this is the slowest part)")
        
        # Start reading (this is the slow part)
        video_data = None
        error = None
        
        def load_data():
            nonlocal video_data, error
            try:
                video_data = tdms[group_name][channel_name][:]
            except Exception as e:
                error = e
        
        thread = threading.Thread(target=load_data)
        thread.start()
        
        # Show spinner while loading
        while thread.is_alive():
            spinner.spin()
            time.sleep(0.1)
        
        thread.join()
        
        if error:
            raise error
        
        spinner.stop(f"Video data loaded! Shape: {video_data.shape}")
        
        # Get dimensions
        if len(video_data.shape) == 3:
            num_frames, height, width = video_data.shape
            is_color = False
        elif len(video_data.shape) == 4:
            num_frames, height, width, channels = video_data.shape
            is_color = True
        else:
            print(f"✗ ERROR: Unexpected shape {video_data.shape}")
            return False
        
        print(f"   📊 Video: {num_frames:,} frames | {height}x{width} | {'Color' if is_color else 'Grayscale'}")
        
        # Create output
        output_path = Path(output_folder) / (tdms_path.stem + ".mp4")
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height), is_color)
        
        if not out.isOpened():
            print("✗ ERROR: Could not create video writer")
            return False
        
        # Step 3: Encode video with progress bar
        print(f"\n🎞️  Step 3/3: Encoding to MP4...")
        
        encoding_start = time.time()
        
        # Progress bar for encoding
        with tqdm(total=num_frames, desc="Encoding frames", 
                  bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]',
                  unit='frames') as pbar:
            
            for i in range(num_frames):
                frame = video_data[i]
                
                # Convert to uint8
                if frame.dtype in [np.float32, np.float64]:
                    if frame.max() <= 1.0:
                        frame = (frame * 255).astype(np.uint8)
                    else:
                        frame = frame.astype(np.uint8)
                else:
                    frame = frame.astype(np.uint8)
                
                # Convert grayscale to BGR
                if not is_color and len(frame.shape) == 2:
                    frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
                
                out.write(frame)
                
                # Update progress bar
                pbar.update(1)
                
                # Update postfix with current FPS
                if i > 0 and i % 10 == 0:
                    elapsed = time.time() - encoding_start
                    current_fps = i / elapsed
                    pbar.set_postfix({'fps': f'{current_fps:.1f}'})
        
        out.release()
        
        # Final stats
        total_time = time.time() - start_time
        encoding_time = time.time() - encoding_start
        file_size = output_path.stat().st_size / (1024 * 1024)
        avg_fps = num_frames / encoding_time
        
        print(f"\n✅ SUCCESS!")
        print(f"   📄 Output: {output_path.name}")
        print(f"   💾 Size: {file_size:.2f} MB")
        print(f"   ⏱️  Total time: {total_time:.1f}s")
        print(f"   🚀 Encoding speed: {avg_fps:.1f} fps")
        
        return True
        
    except KeyError:
        print(f"\n✗ ERROR: Could not find GROUP '{group_name}' or CHANNEL '{channel_name}'")
        return False
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

# ============================================================
# MAIN EXECUTION
# ============================================================

# ============================================================
# CONFIGURATION - CHANGE THESE IF NEEDED
# ============================================================
FOLDER = r"C:\Users\emb-seregog\OneDrive - Embitel Technologies India Private Limited\Desktop\project\porsce_data_Macan\euw-porsche-perception-ppe\c239530d-ad57-4113-bca6-9b5188ae3d62\raw"
OUTPUT = "converted_videos"
FPS = 30

# ============================================================
# START
# ============================================================

print("="*70)
print("🎬 TDMS TO MP4 CONVERTER - WITH PROGRESS BARS")
print("="*70)
print("\nYou'll see:")
print("  🔄 Spinners for loading operations")
print("  📊 Progress bars for encoding")
print("  ⏱️  Time estimates and FPS counters")
print("="*70)

# Create output folder
Path(OUTPUT).mkdir(exist_ok=True)

# Find video files
folder = Path(FOLDER)
video_files = [f for f in folder.glob("*[Vv]ideo*.tdms") if not f.name.startswith('.')]
video_files.sort()

print(f"\n📁 Found {len(video_files)} video file(s):")
for i, f in enumerate(video_files, 1):
    file_size = f.stat().st_size / (1024**3)  # GB
    print(f"   {i}. {f.name} ({file_size:.2f} GB)")

if not video_files:
    print("\n✗ No video files found!")
    sys.exit(1)

# Find pattern (FAST - no data loading)
print("\n" + "="*70)
print("🔍 STEP 1: AUTO-DETECTING VIDEO STRUCTURE")
print("="*70)

result = find_pattern_fast(video_files[0])

if not result:
    print("\n✗ Could not find video structure!")
    sys.exit(1)

GROUP_NAME, CHANNEL_NAME = result

# Convert all files
print("\n" + "="*70)
print(f"🎞️  STEP 2: CONVERTING {len(video_files)} FILE(S)")
print(f"Using: GROUP='{GROUP_NAME}' | CHANNEL='{CHANNEL_NAME}'")
print("="*70)

successful = 0
failed = 0
total_time = 0

# Progress bar for overall conversion
with tqdm(total=len(video_files), desc="Overall progress", 
          bar_format='{l_bar}{bar}| File {n_fmt}/{total_fmt}',
          position=0, leave=True) as overall_pbar:
    
    for i, video_file in enumerate(video_files, 1):
        print(f"\n{'#'*70}")
        print(f"FILE {i}/{len(video_files)}")
        print(f"{'#'*70}")
        
        file_start = time.time()
        
        if convert_file(video_file, GROUP_NAME, CHANNEL_NAME, OUTPUT, FPS):
            successful += 1
            file_time = time.time() - file_start
            total_time += file_time
            
            # Update overall progress
            overall_pbar.update(1)
            overall_pbar.set_postfix({
                'Success': successful, 
                'Failed': failed,
                'Avg time': f'{total_time/successful:.1f}s'
            })
        else:
            failed += 1
            overall_pbar.update(1)
            overall_pbar.set_postfix({
                'Success': successful, 
                'Failed': failed
            })

# Final summary
print(f"\n{'='*70}")
print("📊 FINAL SUMMARY")
print(f"{'='*70}")
print(f"✅ Successful: {successful}/{len(video_files)}")
print(f"❌ Failed: {failed}/{len(video_files)}")
print(f"⏱️  Total time: {total_time:.1f}s ({total_time/60:.1f} minutes)")
if successful > 0:
    print(f"📈 Average time per file: {total_time/successful:.1f}s")
print(f"📁 Output folder: {OUTPUT}/")

if successful > 0:
    print(f"\n{'🎉'*35}")
    print(f"✓ Successfully converted {successful} video(s)!")
    print(f"Check the '{OUTPUT}/' folder for your MP4 files!")
    print(f"{'🎉'*35}")

print("\n" + "="*70)
print("✅ CONVERSION COMPLETE!")
print("="*70)