# Galaxy Book5 Pro 360 rotation and ambient light

On the Samsung 960QHA running Fedora 45 KDE, the Intel Sensor Hub loaded local Samsung firmware. Rotation worked after reboot. The accelerometer reported normal, right-up, left-up and bottom-up orientations. Tilt and changing ambient light readings in lux were also observed. Automatic display brightness adjustment was not evaluated.

[All Galaxy Book5 fixes](https://github.com/tanishchawla/galaxybook5-linux)

## Before installing

```bash
cat /sys/class/dmi/id/product_name
uname -r
sudo journalctl -b -k --no-pager -g 'intel_ish|ishtp|ISH loader'
ls /sys/bus/iio/devices/
sudo dnf install iio-sensor-proxy python3 dracut policycoreutils
monitor-sensor
```

Turn the laptop and vary the light at the sensor. Stop with Ctrl+C. If the readings and orientation already work, skip firmware installation. Check the desktop's rotation settings if only the screen fails to turn.

Use this procedure only for Samsung 960QHA when the target is `intel/ish/ish_lnlm_053dca6a.bin`. That filename is the firmware request for this configuration. Check the local kernel log before proceeding. Do not rename a different image to satisfy another machine's request.

## Locate the Samsung image

Use your own Windows driver export or Samsung driver package. In an elevated Windows terminal use `pnputil /enum-drivers` to locate the Samsung ISH Extension package (`ishheciextensiontemplate.inf`), then `pnputil /export-driver oemNN.inf C:\Drivers` with its published INF number and an existing directory. Look under `FwImage\0003`.

| Item | Reference |
|---|---|
| Samsung extension file | `ishS_SI_5.8.0.7728.bin`, 719,360 bytes |
| SHA-256 of the exported image | `61ee9235b76f7dc7637ef783c50b4c6ee7c79cfc6a08c10a2f7ce3fccfdb5f82` |
| Separate Intel HECI file to skip | `ishS_SI_5.8.0.7726.bin`, 1,014,272 bytes |
| Running firmware reported by the kernel | Base `5.8.0.7726`, project `1.0.0.12691` |

The runtime base version differs from the Samsung filename. The export contains one distinct 719,360-byte ISH candidate matching the logged size. Its hash was checked against the export. The installed machine's firmware digest was not recorded. Use `python3 ish.py status` to compare an existing installation locally.

## Install and verify

From this repository, substitute your path. Review [ish.py](ish.py) before running it with privileges. It refuses unknown images and existing destinations. It writes the firmware under `/usr/lib/firmware/intel/ish/`, adds `/etc/dracut.conf.d/samsung-ish.conf`, records ownership under `/var/lib/galaxybook-ish/` and rebuilds the running kernel's initramfs. The original setup used these firmware and dracut paths. The packaged helper is new.

```bash
image=/path/to/ishS_SI_5.8.0.7728.bin
python3 ish.py check "$image" && sudo python3 ish.py install "$image"
sudo lsinitrd "/boot/initramfs-$(uname -r).img" | grep ish_lnlm_053dca6a
```

If dracut fails, correct the error and rebuild before rebooting. After reboot, run the following and repeat after a kernel update. Retain a known-good kernel until verified.

```bash
python3 ish.py status
sudo journalctl -b -k --no-pager -g 'ISH loader|hid-ishtp'
systemctl status iio-sensor-proxy.service --no-pager
monitor-sensor
```

A successful test includes firmware loading, sensor discovery and changing readings. If the file is present on disk but missing from the boot image, check the dracut drop-in and rebuild with `sudo dracut --force --kver "$(uname -r)"`. If an update supplies firmware at the same path, check RPM ownership before changing anything.

## Rollback

Only for an installation made by this helper, run `sudo python3 ish.py remove`. It checks its marker, file hash and drop-in contents before removal. Reboot after a successful rebuild. Other kernel images retain their previous contents until rebuilt. Earlier manual installations have no marker and must be reviewed separately.

No firmware is included. Credit to Samsung and Intel for the firmware and to the Linux ISH, IIO and iio-sensor-proxy projects for sensor support.
