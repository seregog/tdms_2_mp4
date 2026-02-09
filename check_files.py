import os
from pathlib import Path

folder = r"C:\Users\emb-seregog\OneDrive - Embitel Technologies India Private Limited\Desktop\project\porsce_data_Macan\euw-porsche-perception-ppe\c239530d-ad57-4113-bca6-9b5188ae3d62\raw"

print("=" * 70)
print("Checking folder contents...")
print("=" * 70)
print(f"\nFolder: {folder}\n")

if os.path.exists(folder):
    print("✓ Folder exists!")
    print("\nAll files in folder:")
    print("-" * 70)
    
    all_files = list(Path(folder).iterdir())
    
    tdms_files = []
    hidden_files = []
    other_files = []
    
    for f in all_files:
        if f.is_file():
            if f.name.endswith('.tdms') or f.name.endswith('.TDMS'):
                if f.name.startswith('.'):
                    hidden_files.append(f)
                else:
                    tdms_files.append(f)
            else:
                other_files.append(f)
    
    print(f"\n📊 Summary:")
    print(f"  Total files: {len(all_files)}")
    print(f"  TDMS files (normal): {len(tdms_files)}")
    print(f"  TDMS files (hidden/.azDownload): {len(hidden_files)}")
    print(f"  Other files: {len(other_files)}")
    
    if tdms_files:
        print(f"\n✓ Normal TDMS files found:")
        for f in tdms_files[:10]:
            print(f"  • {f.name}")
        if len(tdms_files) > 10:
            print(f"  ... and {len(tdms_files) - 10} more")
    
    if hidden_files:
        print(f"\n⚠ Hidden/incomplete files (.azDownload):")
        for f in hidden_files[:5]:
            print(f"  • {f.name}")
        if len(hidden_files) > 5:
            print(f"  ... and {len(hidden_files) - 5} more")
        print("\n  These are likely incomplete Azure downloads!")
    
    if other_files:
        print(f"\n📄 Other files (not TDMS):")
        for f in other_files[:5]:
            print(f"  • {f.name}")
        if len(other_files) > 5:
            print(f"  ... and {len(other_files) - 5} more")
    
    # Test if we can actually open the first file
    if tdms_files:
        print(f"\n🔍 Testing first normal TDMS file...")
        try:
            test_file = tdms_files[0]
            with open(test_file, 'rb') as f:
                f.read(10)
            print(f"  ✓ Can read: {test_file.name}")
        except Exception as e:
            print(f"  ✗ Cannot read: {e}")
    
    if hidden_files and not tdms_files:
        print(f"\n🔍 Testing first hidden file...")
        try:
            test_file = hidden_files[0]
            with open(test_file, 'rb') as f:
                f.read(10)
            print(f"  ✓ Can read: {test_file.name}")
        except Exception as e:
            print(f"  ✗ Cannot read: {e}")
            print("\n  ⚠ These files may still be downloading or are corrupted!")

else:
    print("✗ Folder does not exist!")
    print("\nPlease check the path is correct.")

print("\n" + "=" * 70)