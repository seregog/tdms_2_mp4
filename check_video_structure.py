"""
Quick TDMS Video Checker - See if it's actually video data
"""

from nptdms import TdmsFile
from pathlib import Path

TDMS_FILE = r"C:\Users\emb-seregog\OneDrive - Embitel Technologies India Private Limited\Desktop\project\porsce_data_Macan\euw-porsche-perception-ppe\c239530d-ad57-4113-bca6-9b5188ae3d62\raw\20240428_135623_LEO-VI-800_MFK5_Video_CH1-FHD_0001.tdms"

print("Opening TDMS file...")
tdms = TdmsFile.read(TDMS_FILE)

print("\nChecking 'Stream/data' channel...")

channel = tdms['Stream']['data']

print(f"✓ Found channel with {len(channel):,} elements")
print(f"\nData type: {channel.data_type}")
print(f"Length: {len(channel):,}")

# Try to read just the FIRST 100 elements (fast test)
print("\n🔍 Reading first 100 elements to check structure...")
sample = channel[:100]

print(f"✓ Sample loaded!")
print(f"  Type: {type(sample)}")
print(f"  Shape: {sample.shape if hasattr(sample, 'shape') else 'N/A'}")
print(f"  Data type: {sample.dtype if hasattr(sample, 'dtype') else 'N/A'}")

# Check if it looks like video
if hasattr(sample, 'shape'):
    if len(sample.shape) == 1:
        print("\n⚠️  WARNING: This looks like 1D data (not video frames!)")
        print("   Video should be 2D (grayscale) or 3D (color)")
        print("\n💡 This might be raw sensor data, not video!")
    elif len(sample.shape) == 2:
        print("\n✓ This looks like it could be grayscale video frames")
        print(f"   Each element might be a pixel")
    else:
        print(f"\n✓ This has {len(sample.shape)}D structure")
else:
    print("\n⚠️  WARNING: Not array data!")

# Check mipimeta channel (this might be the video!)
print("\n" + "="*70)
print("🔍 Checking 'mipimeta' channel (might be video metadata)...")
print("="*70)

meta_channel = tdms['Stream']['mipimeta']
print(f"Length: {len(meta_channel):,}")
print(f"Data type: {meta_channel.data_type}")

print("\nReading first 100 elements of mipimeta...")
meta_sample = meta_channel[:100]
print(f"✓ Sample loaded!")
print(f"  Shape: {meta_sample.shape if hasattr(meta_sample, 'shape') else 'N/A'}")
print(f"  Data type: {meta_sample.dtype if hasattr(meta_sample, 'dtype') else 'N/A'}")

print("\n" + "="*70)
print("RECOMMENDATION:")
print("="*70)

# Check if data channel makes sense as video
total_elements = len(channel)
# FHD = 1920 × 1080 = 2,073,600 pixels per frame
# If 1,128,038,400 elements / 2,073,600 = ~544 frames

possible_frames_fhd = total_elements / (1920 * 1080)
possible_frames_hd = total_elements / (1280 * 720)

print(f"\nIf this is FHD (1920×1080) video:")
print(f"  Possible frames: {possible_frames_fhd:.1f}")

print(f"\nIf this is HD (1280×720) video:")
print(f"  Possible frames: {possible_frames_hd:.1f}")

print("\n💡 If these numbers make sense, it might be video.")
print("💡 If not, this might be raw data that needs special processing.")