"""
TDMS to MP4 BATCH CONVERTER - Fixed Version
Converts ALL TDMS files in a folder to MP4 videos
Automatically skips hidden/incomplete Azure download files

Created for: Porsche ADAS Dataset Processing
"""

import numpy as np
import cv2
from nptdms import TdmsFile
from pathlib import Path
import sys
import os

# ============================================================
# Pretty printing for terminal
# ============================================================
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    END = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.CYAN}{'=' * 70}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.CYAN}{text:^70}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.CYAN}{'=' * 70}{Colors.END}\n")

def print_success(text):
    print(f"{Colors.GREEN}✓ {text}{Colors.END}")

def print_error(text):
    print(f"{Colors.RED}✗ {text}{Colors.END}")

def print_info(text):
    print(f"{Colors.BLUE}ℹ {text}{Colors.END}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠ {text}{Colors.END}")

# ============================================================
# Find all TDMS files in a folder (SKIP HIDDEN FILES)
# ============================================================
def find_tdms_files(folder_path):
    """
    Find all .tdms files in the specified folder
    Automatically ignores:
    - .txt files
    - Hidden files (starting with .)
    - .azDownload temporary files
    """
    folder = Path(folder_path)
    
    if not folder.exists():
        print_error(f"Folder not found: {folder_path}")
        return []
    
    if not folder.is_dir():
        print_error(f"Not a folder: {folder_path}")
        return []
    
    # Find all .tdms files
    tdms_files = []
    
    for file in folder.iterdir():
        if file.is_file():
            # Check if it's a TDMS file
            if file.suffix.lower() == '.tdms':
                # Skip hidden files (starting with .)
                if not file.name.startswith('.'):
                    tdms_files.append(file)
    
    # Sort by name
    tdms_files.sort()
    
    return tdms_files

# ============================================================
# Inspect ALL TDMS files in folder
# ============================================================
def inspect_all_tdms(folder_path):
    """
    Inspect all TDMS files and find video data
    """
    print_header("INSPECTING ALL TDMS FILES")
    
    tdms_files = find_tdms_files(folder_path)
    
    if not tdms_files:
        print_error(f"No TDMS files found in: {folder_path}")
        print_info("The folder contains no valid .tdms files")
        print_warning("Please check:")
        print("  1. Folder path is correct")
        print("  2. Files have .tdms extension")
        print("  3. Files are not hidden (don't start with .)")
        return None
    
    print_success(f"Found {len(tdms_files)} valid TDMS file(s)")
    print_info(f"(Skipped hidden files and .azDownload files)")
    print()
    
    # Show list of files found
    print(f"{Colors.BOLD}📋 TDMS Files Found:{Colors.END}")
    for i, tdms_file in enumerate(tdms_files[:10], 1):
        print(f"  {i}. {tdms_file.name}")
    if len(tdms_files) > 10:
        print(f"  ... and {len(tdms_files) - 10} more")
    print()
    
    # Inspect first file to understand structure
    print_info("Inspecting first file to understand structure...")
    print(f"File: {tdms_files[0].name}\n")
    
    try:
        tdms_file = TdmsFile.read(str(tdms_files[0]))
        
        print(f"{Colors.BOLD}📋 File Structure:{Colors.END}")
        print("-" * 70)
        
        video_candidates = []
        
        for group in tdms_file.groups():
            print(f"\n{Colors.BOLD}📁 GROUP: '{group.name}'{Colors.END}")
            
            for channel in group.channels():
                print(f"  {Colors.CYAN}📊 Channel: '{channel.name}'{Colors.END}")
                print(f"     • Data type: {channel.data_type}")
                print(f"     • Length: {len(channel)}")
                
                try:
                    data = channel[:]
                    if hasattr(data, 'shape'):
                        print(f"     • Shape: {data.shape}")
                        
                        if len(data.shape) >= 3:
                            print(f"     {Colors.GREEN}⭐ LOOKS LIKE VIDEO DATA!{Colors.END}")
                            video_candidates.append({
                                'group': group.name,
                                'channel': channel.name,
                                'shape': data.shape
                            })
                except Exception as e:
                    pass
        
        print("\n" + "-" * 70)
        
        if video_candidates:
            print_success(f"Found {len(video_candidates)} potential video channel(s):")
            for i, candidate in enumerate(video_candidates, 1):
                print(f"\n  {i}. Group: '{candidate['group']}'")
                print(f"     Channel: '{candidate['channel']}'")
                print(f"     Shape: {candidate['shape']}")
            
            print(f"\n{Colors.BOLD}📝 Next Steps:{Colors.END}")
            print("  1. Update GROUP_NAME and CHANNEL_NAME in the script")
            print("  2. Uncomment the conversion code (Step 2 & 3)")
            print("  3. Run the script again")
            
            return video_candidates[0]
        else:
            print_warning("No obvious video data found in first file")
            print_info("Checking other files for video data...")
            
            # Try other files
            for tdms_path in tdms_files[1:]:
                if 'Video' in tdms_path.name or 'video' in tdms_path.name:
                    print(f"\nTrying: {tdms_path.name}")
                    try:
                        tdms_file = TdmsFile.read(str(tdms_path))
                        for group in tdms_file.groups():
                            for channel in group.channels():
                                try:
                                    data = channel[:]
                                    if hasattr(data, 'shape') and len(data.shape) >= 3:
                                        print_success(f"Found video in: {tdms_path.name}")
                                        print(f"  Group: '{group.name}'")
                                        print(f"  Channel: '{channel.name}'")
                                        print(f"  Shape: {data.shape}")
                                        return {
                                            'group': group.name,
                                            'channel': channel.name,
                                            'shape': data.shape
                                        }
                                except:
                                    pass
                    except:
                        pass
            
            print_warning("No video data found in any files")
            return None
            
    except Exception as e:
        print_error(f"Error inspecting file: {e}")
        import traceback
        traceback.print_exc()
        return None

# ============================================================
# Convert single TDMS to MP4
# ============================================================
def convert_single_tdms(tdms_path, group_name, channel_name, output_folder, fps=30):
    """
    Convert one TDMS file to MP4
    """
    try:
        tdms_file = TdmsFile.read(str(tdms_path))
        video_channel = tdms_file[group_name][channel_name]
        video_data = video_channel[:]
        
        if len(video_data.shape) == 3:
            num_frames, height, width = video_data.shape
            is_color = False
        elif len(video_data.shape) == 4:
            num_frames, height, width, channels = video_data.shape
            is_color = True
        else:
            raise ValueError(f"Unexpected shape: {video_data.shape}")
        
        output_name = tdms_path.stem + ".mp4"
        output_path = Path(output_folder) / output_name
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height), is_color)
        
        if not out.isOpened():
            raise Exception("Could not create video writer")
        
        for i in range(num_frames):
            frame = video_data[i]
            
            if frame.dtype == np.float32 or frame.dtype == np.float64:
                if frame.max() <= 1.0:
                    frame = (frame * 255).astype(np.uint8)
                else:
                    frame = frame.astype(np.uint8)
            else:
                frame = frame.astype(np.uint8)
            
            if not is_color and len(frame.shape) == 2:
                frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
            
            out.write(frame)
        
        out.release()
        
        if output_path.exists():
            file_size = output_path.stat().st_size / (1024 * 1024)
            return True, f"{output_name} ({file_size:.2f} MB, {num_frames} frames, {width}x{height})"
        else:
            return False, "File not created"
            
    except KeyError:
        return False, f"Could not find Group '{group_name}' or Channel '{channel_name}'"
    except Exception as e:
        return False, str(e)

# ============================================================
# Batch convert all TDMS files
# ============================================================
def batch_convert_tdms(folder_path, group_name, channel_name, output_folder="converted_videos", fps=30):
    """
    Convert all TDMS files in folder to MP4
    """
    print_header("BATCH CONVERTING TDMS FILES")
    
    tdms_files = find_tdms_files(folder_path)
    
    if not tdms_files:
        print_error(f"No TDMS files found in: {folder_path}")
        return
    
    print_success(f"Found {len(tdms_files)} TDMS file(s) to convert")
    print()
    
    output_path = Path(output_folder)
    output_path.mkdir(exist_ok=True)
    print_info(f"Output folder: {output_folder}/")
    print()
    
    successful = 0
    failed = 0
    failed_files = []
    
    for i, tdms_path in enumerate(tdms_files, 1):
        print(f"{Colors.BOLD}[{i}/{len(tdms_files)}] {tdms_path.name}{Colors.END}")
        
        success, message = convert_single_tdms(
            tdms_path, 
            group_name, 
            channel_name, 
            output_folder, 
            fps
        )
        
        if success:
            print_success(f"  ✓ {message}")
            successful += 1
        else:
            print_error(f"  ✗ {message}")
            failed += 1
            failed_files.append(tdms_path.name)
        
        print()
    
    print("-" * 70)
    print(f"\n{Colors.BOLD}📊 Conversion Summary:{Colors.END}")
    print(f"  ✓ Successful: {successful}/{len(tdms_files)}")
    print(f"  ✗ Failed: {failed}/{len(tdms_files)}")
    print(f"  📁 Output folder: {output_folder}/")
    
    if failed_files:
        print(f"\n{Colors.YELLOW}Failed files:{Colors.END}")
        for fname in failed_files:
            print(f"  • {fname}")
    
    if successful > 0:
        print(f"\n{Colors.GREEN}✓ Successfully converted {successful} file(s) to MP4!{Colors.END}")

# ============================================================
# Batch extract frames
# ============================================================
def batch_extract_frames(folder_path, group_name, channel_name, output_folder="extracted_frames", frame_interval=1):
    """
    Extract frames from all TDMS files
    """
    print_header("BATCH EXTRACTING FRAMES")
    
    tdms_files = find_tdms_files(folder_path)
    
    if not tdms_files:
        print_error(f"No TDMS files found in: {folder_path}")
        return
    
    print_success(f"Found {len(tdms_files)} TDMS file(s)")
    print()
    
    Path(output_folder).mkdir(exist_ok=True)
    print_info(f"Output folder: {output_folder}/")
    print()
    
    total_frames = 0
    successful = 0
    failed = 0
    
    for i, tdms_path in enumerate(tdms_files, 1):
        print(f"{Colors.BOLD}[{i}/{len(tdms_files)}] {tdms_path.name}{Colors.END}")
        
        try:
            tdms_file = TdmsFile.read(str(tdms_path))
            video_channel = tdms_file[group_name][channel_name]
            video_data = video_channel[:]
            
            if len(video_data.shape) == 3:
                num_frames, height, width = video_data.shape
            elif len(video_data.shape) == 4:
                num_frames, height, width, channels = video_data.shape
            else:
                raise ValueError(f"Unexpected shape: {video_data.shape}")
            
            file_folder = Path(output_folder) / tdms_path.stem
            file_folder.mkdir(exist_ok=True)
            
            frame_count = 0
            for j in range(0, num_frames, frame_interval):
                frame = video_data[j]
                
                if frame.dtype == np.float32 or frame.dtype == np.float64:
                    if frame.max() <= 1.0:
                        frame = (frame * 255).astype(np.uint8)
                    else:
                        frame = frame.astype(np.uint8)
                else:
                    frame = frame.astype(np.uint8)
                
                output_path = file_folder / f"frame_{j:06d}.png"
                cv2.imwrite(str(output_path), frame)
                frame_count += 1
            
            print_success(f"  ✓ Extracted {frame_count} frames → {file_folder.name}/")
            successful += 1
            total_frames += frame_count
            
        except KeyError:
            print_error(f"  ✗ Could not find Group '{group_name}' or Channel '{channel_name}'")
            failed += 1
        except Exception as e:
            print_error(f"  ✗ {e}")
            failed += 1
        
        print()
    
    print("-" * 70)
    print(f"\n{Colors.BOLD}📊 Extraction Summary:{Colors.END}")
    print(f"  ✓ Successful: {successful}/{len(tdms_files)} files")
    print(f"  ✗ Failed: {failed}/{len(tdms_files)} files")
    print(f"  🖼️  Total frames: {total_frames}")
    print(f"  📁 Output folder: {output_folder}/")

# ============================================================
# MAIN EXECUTION
# ============================================================
if __name__ == "__main__":
    print_header("🎬 BATCH TDMS TO MP4 CONVERTER 🎬")
    
    print(f"{Colors.BOLD}Porsche ADAS Dataset Converter - Fixed Version{Colors.END}")
    print("Automatically skips hidden/temporary Azure download files")
    print("\n" + "-" * 70 + "\n")
    
    # ============================================================
    # 📝 CONFIGURATION
    # ============================================================
    
    TDMS_FOLDER = r"C:\Users\emb-seregog\OneDrive - Embitel Technologies India Private Limited\Desktop\project\porsce_data_Macan\euw-porsche-perception-ppe\c239530d-ad57-4113-bca6-9b5188ae3d62\raw"
    
    # UPDATE THESE after inspection:
    GROUP_NAME = "Camera"
    CHANNEL_NAME = "Frames"
    
    OUTPUT_VIDEOS_FOLDER = "converted_videos"
    OUTPUT_FRAMES_FOLDER = "extracted_frames"
    VIDEO_FPS = 30
    FRAME_INTERVAL = 1
    
    # ============================================================
    # STEP 1: INSPECT
    # ============================================================
    
    print(f"{Colors.BOLD}Current Settings:{Colors.END}")
    print(f"  📁 TDMS Folder: {TDMS_FOLDER}")
    print(f"  📁 Output Videos: {OUTPUT_VIDEOS_FOLDER}/")
    print(f"  🎬 Video FPS: {VIDEO_FPS}")
    print()
    
    video_candidate = inspect_all_tdms(TDMS_FOLDER)
    
    if not video_candidate:
        print_warning("\nInspection failed or no video data found.")
        sys.exit(1)
    
    print(f"\n{Colors.BOLD}✓ Inspection Complete!{Colors.END}")
    print(f"\n{Colors.YELLOW}📝 TODO: Update these lines in the script:{Colors.END}")
    print(f'  GROUP_NAME = "{video_candidate["group"]}"')
    print(f'  CHANNEL_NAME = "{video_candidate["channel"]}"')
    print()
    
    # ============================================================
    # STEP 2 & 3: UNCOMMENT AFTER UPDATING GROUP/CHANNEL
    # ============================================================
    
    # # Batch convert
    # batch_convert_tdms(
    #     folder_path=TDMS_FOLDER,
    #     group_name=GROUP_NAME,
    #     channel_name=CHANNEL_NAME,
    #     output_folder=OUTPUT_VIDEOS_FOLDER,
    #     fps=VIDEO_FPS
    # )
    
    # # Extract frames (optional)
    # batch_extract_frames(
    #     folder_path=TDMS_FOLDER,
    #     group_name=GROUP_NAME,
    #     channel_name=CHANNEL_NAME,
    #     output_folder=OUTPUT_FRAMES_FOLDER,
    #     frame_interval=FRAME_INTERVAL
    # )
    
    print_header("🎉 SCRIPT COMPLETE! 🎉")