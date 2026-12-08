# Build your own hConsole

Parts list and assembly notes for building a ham-ready uConsole from scratch. Prices are in USD, checked December 2026, and don't include shipping.

## Parts list

| # | Part | Get it from | Price | Notes |
|---|------|-------------|-------|-------|
| 1 | **uConsole Kit RPI-CM4 Lite** | [ClockworkPi](https://clockworkpi.com/product-page/uconsole-kit-rpi-cm4-lite) or [Amazon](https://www.amazon.com/dp/B0GSR7KWWL?linkCode=ml1&tag=zbm2industrie-20&linkId=a7bdad4221b15c859c5c933ea398ddc7) | $129 and up (ClockworkPi), $362 with CM4 (Amazon) | Mainboard, CM4 adapter board, screen, keyboard, battery module, speakers, shell and hex key. Pick "Core" to get a CM4 4GB with WiFi included, or "Non-core" to bring your own module. Lead time from ClockworkPi is about **90 business days**; the Amazon kit (v3.14 mainboard, CM4104000 Lite with WiFi included) ships right away. |
| 2 | **Compute module** (skip if you bought "Core") | Raspberry Pi resellers | about $60–100 | **CM4104000** (4GB RAM, WiFi/BT, no eMMC) is the safe pick. The ClockworkPi adapter also takes a CM5. Use a module with WiFi, because the uConsole has no Ethernet. |
| 3 | **2× 18650 cells, Samsung 35E** | [18650 Battery Store](https://www.18650batterystore.com/pages/recommended-18650-batteries) | about $10–12 each | These are what the uConsole community runs. Ignore any listing over 3500 mAh, because those are fake. Both cells must be the same model and charge level. |
| 4 | **microSD card, 64 GB+, A2** | Samsung PRO Plus / EVO Plus | about $10–20 | Non-core kits don't include a card. The ham apps and Hamlib build need room: 32 GB fills up fast. |
| 5 | **HackerGadgets AIO V2** (RTL-SDR, LoRa, GPS, RTC, USB hub, Ethernet) | [HackerGadgets](https://hackergadgets.com) or [Amazon](https://www.amazon.com/dp/B0GXJPHGYH?linkCode=ml1&tag=zbm2industrie-20&linkId=5cede77678257d59b06e340b8a4a65fe) | $92 (HackerGadgets), $180 (Amazon) | Replaces the stock Ext. module. LoRa comes tuned for 860–960 MHz (915 US). A 433 MHz LoRa version costs $5 more. HackerGadgets also sells an upgrade kit with an NVMe adapter and battery board. |
| 6 | **Antennas** | [ZBM2 Industries](https://zbm2industries.com) | $40 each | LoRa, GPS, SDR and WiFi/Bluetooth: see below |
| 7 | **USB-C charger, 5 V / 3 A** | any | | The uConsole charges and runs from the USB-C port on the battery side. |
| 8 | **ELECOM NESTOUT Gear Case, Small** | [Amazon](https://www.amazon.com/dp/B0FV2KGSBS?linkCode=ml1&tag=zbm2industrie-20&linkId=c5d39cf93e058ded74b76eefcc7d1734), [nestout.com](https://nestout.com/products/gear-case-small), [Field & Stream](https://shop.fieldandstream.com/products/gear-case-small) | about $50–60 | Square zip-up hard case, 8.7 × 8.7 × 3.9 in, black or sand. Holds the uConsole, charger, spare 18650s and antennas. KO6EJV's pick. |
| 9 | **Antenna support (3D print)** | [MakerWorld: Clockwork uConsole HackerGadgets Antenna Support](https://makerworld.com/en/models/2844499-clockwork-uconsole-hackergadgets-antenna-support) | free to print | Printed support for the antennas on the AIO board. |

<sub>As an Amazon Associate, ZBM2 Industries earns from qualifying purchases made through Amazon links on this page. It costs you nothing extra.</sub>

### Antennas from ZBM2

Everything below is on [zbm2industries.com](https://zbm2industries.com). All the mesh antennas are in the [Mesh collection](https://zbm2industries.com/collections/mesh).

| Antenna | Use it for | Price |
|---------|-----------|-------|
| [Mesh Goose Neck 915 MHz (SMA)](https://zbm2industries.com/products/mesh-goose-neck) | AIO LoRa port: MeshCore / Meshtastic, bends up out of the way | $40.99 |
| [V2 Mesh Whip 915 MHz](https://zbm2industries.com/products/v2-mesh-whip) | AIO LoRa port: most range | $39.99 |
| [The Stubby, GPS (L1)](https://zbm2industries.com/products/the-stubby-antenna) | AIO GPS port | $40 |
| [The Stubby, Bluetooth/WiFi](https://zbm2industries.com/products/the-stubby-antenna) | WiFi / Bluetooth | $40 |
| [The Stubby, BNC tri-band (2 m / 70 cm / 900)](https://zbm2industries.com/products/the-stubby-antenna) | AIO LoRa port (915) or SDR, short and pocketable. Needs the SMA M to BNC F adapter | $40 |
| [Foul Weather Whip V2 Ham](https://zbm2industries.com/products/foul-weather-whip-antenna-v2) | AIO SDR port: 2 m / 70 cm receive | $38.99 |
| [SMA M to BNC F adapter](https://zbm2industries.com/products/sma-male-to-bnc-female-adapter) | Any BNC antenna (Stubby tri-band, Foul Weather) on the AIO ports | $8.99 |

The AIO V2's antenna jacks across the top are **SMA female**, so use SMA-male antennas, or the SMA-male-to-BNC-female adapter for BNC antennas.

## Assembly

1. **Compute module onto the adapter board.** Press it on firmly and evenly; both connectors must click fully home. Then seat the adapter board on the mainboard.
2. **Boot check before closing the shell.** Plug in USB-C with no batteries. If the LED only blinks dimly and nothing starts, reseat the adapter board first. That fixes most "won't boot" and "no keyboard / no USB" problems.
3. **Swap in the AIO V2** in place of the stock Ext. module, and screw on its antennas. Never transmit on LoRa without an antenna on the port.
4. **Batteries:** put both 18650 cells in matching the + / − marks in the battery module.
5. **Flash the image.** Use the ClockworkPi image or Rex's Trixie / Bookworm image for the uConsole. In Raspberry Pi Imager, set the WiFi, user and SSH before you write the card.
6. **First boot:** if the card wasn't expanded, run `sudo raspi-config nonint do_expand_rootfs` and reboot, or installs will run out of space.
7. **Install hConsole:**

   ```
   curl -fsSL https://raw.githubusercontent.com/ko6ejv/hConsole/main/install.sh | bash
   ```

### AIO V2 note

On the V2 board, GPS, LoRa, the SDR and the internal USB ports are powered through GPIOs and start **off**: GPS on GPIO 27, LoRa on 16, SDR on 7 and internal USB on 23. HackerGadgets' `hackergadgets-uconsole-aio-board` package switches them on. If GPS or LoRa shows nothing, check that first.

## Rough total

| Build | About |
|-------|-------|
| Kit with CM4 core + batteries + 64 GB card | $210–250 |
| Plus AIO V2 | $300–340 |
| Plus ZBM2 LoRa + GPS + 2 m / 70 cm antennas | $420–460 |
