"""Optional technician-operated loader. Never invoked on application launch."""
import sys,subprocess,hashlib,json,re
from pathlib import Path
from serial.tools.list_ports import comports
base=Path(__file__).resolve().parent/'firmware'
def verify():
    manifest=json.loads((base/'manifest.json').read_text())
    for f,digest in manifest.items():
        if hashlib.sha256((base/f).read_bytes()).hexdigest()!=digest:
            raise ValueError('Different or damaged file: '+f)
    print('Files match the build manifest.')
def main():
    verify()
    if '--check-only' in sys.argv: return
    if '--technician' not in sys.argv: sys.exit('Read bench/README.md before programming. No write.')
    print("""TECHNICIAN ONLY - writes firmware and partition layout.
ONLY classic ESP32-WROOM-32, 4 MB, normal unencrypted development board, R100.
Never use with S2/S3/C3, security-enabled, unknown or production boards.
This replaces installed software. Save the shop source and data separately.
Disconnect 12 V and all other boards. USB only. Close any programs using the port.
Press Enter without typing to quit.""")
    available={p.device:p.description for p in comports() if re.fullmatch('COM[0-9]+',p.device)}
    for k,v in available.items(): print(k,v)
    port=input('Type the confirmed board port, e.g. COM5: ').strip().upper()
    if not port or port not in available: sys.exit('Cancelled. No write.')
    if input('Type CHECK to identify this board and reset it: ')!='CHECK':sys.exit('Cancelled.')
    import importlib.metadata
    if importlib.metadata.version('esptool') != '4.5.1':
        sys.exit('Use esptool 4.5.1 in a dedicated environment. No write.')
    tool=[sys.executable,'-m','esptool','--chip','esp32','--port',port,'--baud','115200']
    check=subprocess.run(tool+['flash_id'],capture_output=True,text=True)
    print(check.stdout,check.stderr)
    if check.returncode or not re.search(r'Detected flash size:\s*4MB\b',check.stdout):
        sys.exit('Stopped. Could not confirm 4 MB classic ESP32. Ask the technician.')
    if input('With permission and backup, type WRITE '+port+' to replace the program: ')!='WRITE '+port:
        sys.exit('Cancelled. No write.')
    cmd=tool+['--before','default_reset','--after','hard_reset','write_flash','-z',
              '--flash_mode','dio','--flash_freq','40m','--flash_size','4MB']
    for off,file in [('0x1000','bootloader.bin'),('0x8000','partitions.bin'),('0xe000','boot_app0.bin'),('0x10000','KAAN_Fan.bin')]:
        cmd.extend([off,str(base/file)])
    rc=subprocess.run(cmd).returncode
    if rc:sys.exit('Upload failed. Keep 12 V disconnected. Ask the technician to check the board and USB.')
    print('Upload completed. Verify new KAAN lines over USB before adding fan power.')
if __name__=='__main__':main()
