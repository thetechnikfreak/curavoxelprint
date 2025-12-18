# VoxePrint - Cura Plugin for Voxelab Printers

A Cura slicer plugin that enables direct WiFi printing to Voxelab 3D printers with integrated monitoring and Home Assistant smart socket control.

## Features

- **Direct WiFi Printing**: Send G-code directly to your Voxelab printer over WiFi
- **Live Monitoring**: View temperatures, print progress, and printer status in Cura's Monitor tab
- **Print Controls**: Pause, resume, and stop prints remotely
- **Home Assistant Integration**: Turn your printer on/off via smart socket

## Supported Printers

- Voxelab Aquila Pro

## Installation

### Method 1: Manual Installation

1. Download this plugin folder
2. Copy the `VoxePrint` folder to your Cura plugins directory:
   - **Windows**: `%APPDATA%\cura\5.x\plugins\`
   - **macOS**: `~/Library/Application Support/cura/5.x/plugins/`
   - **Linux**: `~/.local/share/cura/5.x/plugins/`
3. Restart Cura

### Method 2: From Source

```
git clone https://github.com/yourusername/VoxePrint.git
```

Then copy the `CuraPlugin/VoxePrint` folder to your Cura plugins directory.

## Configuration

### Printer Setup

1. Open Cura
2. Go to **Extensions → VoxePrint → Configure**
3. Enter your printer's settings:
   - **IP Address**: Your printer's IP address (e.g., `192.168.1.100`)
   - **Port**: Default is `8899`
   - **Auto-start print**: Enable to automatically start printing after upload
4. Click **Save**

### Finding Your Printer's IP Address

1. On your Voxelab printer, go to **Settings → Network/WiFi**
2. The IP address should be displayed on screen
3. Alternatively, check your router's connected devices list

### Home Assistant Setup (Optional)

To control your printer's power via a smart socket:

1. **Create a Long-Lived Access Token in Home Assistant:**
   - Go to your Home Assistant instance
   - Click on your profile (bottom left)
   - Scroll to **Long-Lived Access Tokens**
   - Click **Create Token**
   - Give it a name (e.g., "Cura VoxePrint")
   - Copy the token (you won't see it again!)

2. **Configure in Cura:**
   - Go to **Extensions → VoxePrint → Configure**
   - Enter your Home Assistant settings:
     - **HA URL**: Your Home Assistant URL (e.g., `http://homeassistant.local:8123`)
     - **Access Token**: Paste the token you created
     - **Entity ID**: Your smart socket entity (e.g., `switch.printer_socket`)
   - Click **Save**

3. **Test the connection:**
   - Click **Turn ON** or **Turn OFF** in the settings dialog

## Usage

### Printing

1. Slice your model in Cura as usual
2. Click **Send to Voxelab**
3. The G-code will be uploaded and printing will start (if auto-start is enabled)

### Monitoring

1. Go to the **Monitor** tab in Cura
2. View real-time information:
   - Hotend and bed temperatures
   - Print progress
   - Connection status
3. Use the control buttons:
   - **Refresh**: Update status manually
   - **Pause/Resume**: Control the current print
   - **Stop**: Cancel the current print
   - **Turn Printer ON/OFF**: Control power via Home Assistant

## Troubleshooting

### "Cannot connect to printer"

- Verify the IP address is correct
- Ensure your computer and printer are on the same network
- Check if port 8899 is not blocked by a firewall
- Make sure the printer is turned on and connected to WiFi

### "Connection drops during print"

- The printer may disconnect when idle - this is normal
- Large files may take time to upload
- Check your WiFi signal strength

### "Home Assistant not working"

- Verify the URL is correct (include `http://` or `https://`)
- Make sure the access token is valid and not expired
- Check the entity ID matches exactly (case-sensitive)
- Test your Home Assistant API directly:
  ```
  curl -X POST -H "Authorization: Bearer YOUR_TOKEN" \
       -H "Content-Type: application/json" \
       -d '{"entity_id": "switch.your_entity"}' \
       http://homeassistant.local:8123/api/services/switch/turn_on
  ```

## Technical Details


### Requirements

- Cura 5.0 or later (API version 8)
- Python 3.10+
- PyQt6

## License

MIT License - see LICENSE file for details.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## Credits

Based on the VoxePrint Python Script for sending files to the Voxelab Aquila Pro.
Original VoxePrint: [https://github.com/kpeharda60-gif/VoxePrint](https://github.com/kpeharda60-gif/VoxePrint)
