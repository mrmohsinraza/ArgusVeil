from .ui import *
from .net import fetch, jget
import os, re, struct, hashlib, math, zlib, urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

if "panel" not in globals():
    def panel(title, rows):
        print("  " + col(str(title), "cyan"))
        for row in rows:
            if isinstance(row, (list, tuple)) and len(row) >= 2:
                print("    " + col(str(row[0]) + ":", "grey") + " " + str(row[1]))
            else:
                print("    " + str(row))
if "table" not in globals():
    def table(headers, rows):
        widths = [len(str(h)) for h in headers]
        for row in rows:
            for i, cell in enumerate(row):
                if i < len(widths):
                    widths[i] = max(widths[i], min(len(str(cell)), 72))
        print("  " + "  ".join(col(str(h).ljust(widths[i]), "cyan") for i, h in enumerate(headers)))
        print("  " + "  ".join("-" * widths[i] for i in range(len(headers))))
        for row in rows:
            print("  " + "  ".join(str(c)[:72].ljust(widths[i]) for i, c in enumerate(row)))

G = {}
RAW = {}
ST = {}
TYPE_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8, 13: 4, 16: 8, 17: 8, 18: 8}
TYPE_NAMES = {1: "BYTE", 2: "ASCII", 3: "SHORT", 4: "LONG", 5: "RATIONAL", 6: "SBYTE", 7: "UNDEFINED", 8: "SSHORT", 9: "SLONG", 10: "SRATIONAL", 11: "FLOAT", 12: "DOUBLE", 13: "IFD", 16: "LONG8", 17: "SLONG8", 18: "IFD8"}
T_IFD0 = {0x00FE: "NewSubfileType", 0x00FF: "SubfileType", 0x0100: "ImageWidth", 0x0101: "ImageHeight", 0x0102: "BitsPerSample", 0x0103: "Compression", 0x0106: "PhotometricInterpretation", 0x0107: "Thresholding", 0x0108: "CellWidth", 0x0109: "CellLength", 0x010A: "FillOrder", 0x010D: "DocumentName", 0x010E: "ImageDescription", 0x010F: "Make", 0x0110: "Model", 0x0111: "StripOffsets", 0x0112: "Orientation", 0x0115: "SamplesPerPixel", 0x0116: "RowsPerStrip", 0x0117: "StripByteCounts", 0x011A: "XResolution", 0x011B: "YResolution", 0x011C: "PlanarConfiguration", 0x0128: "ResolutionUnit", 0x012D: "TransferFunction", 0x0131: "Software", 0x0132: "ModifyDate", 0x013B: "Artist", 0x013C: "HostComputer", 0x013D: "Predictor", 0x013E: "WhitePoint", 0x013F: "PrimaryChromaticities", 0x0142: "TileWidth", 0x0143: "TileLength", 0x0144: "TileOffsets", 0x0145: "TileByteCounts", 0x014A: "SubIFDs", 0x0156: "TransferRange", 0x0200: "JPEGProc", 0x0201: "JPEGInterchangeFormat", 0x0202: "JPEGInterchangeFormatLength", 0x0211: "YCbCrCoefficients", 0x0212: "YCbCrSubSampling", 0x0213: "YCbCrPositioning", 0x0214: "ReferenceBlackWhite", 0x02BC: "ApplicationNotes", 0x4746: "Rating", 0x4749: "RatingPercent", 0x503B: "PrintIM", 0x7000: "SonyRawFileType", 0x7010: "SonyToneCurve", 0x828D: "CFARepeatPatternDim", 0x828E: "CFAPattern", 0x8298: "Copyright", 0x829A: "ExposureTime", 0x829D: "FNumber", 0x83BB: "IPTC-NAA", 0x8649: "PhotoshopSettings", 0x8769: "ExifOffset", 0x8773: "InterColorProfile", 0x8825: "GPSOffset", 0x935C: "ImageSourceData", 0x9C9B: "XPTitle", 0x9C9C: "XPComment", 0x9C9D: "XPAuthor", 0x9C9E: "XPKeywords", 0x9C9F: "XPSubject", 0xA480: "GDALMetadata", 0xA481: "GDALNoData", 0xC4A5: "PrintImageMatching", 0xC612: "DNGVersion", 0xC613: "DNGBackwardVersion", 0xC614: "UniqueCameraModel", 0xC615: "LocalizedCameraModel", 0xC616: "CFAPlaneColor", 0xC617: "CFALayout", 0xC618: "LinearizationTable", 0xC619: "BlackLevelRepeatDim", 0xC61A: "BlackLevel", 0xC61C: "WhiteLevel", 0xC61D: "DefaultScale", 0xC61E: "DefaultCropOrigin", 0xC61F: "DefaultCropSize", 0xC621: "ColorMatrix1", 0xC622: "ColorMatrix2", 0xC623: "CameraCalibration1", 0xC624: "CameraCalibration2", 0xC625: "ReductionMatrix1", 0xC626: "ReductionMatrix2", 0xC627: "AnalogBalance", 0xC628: "AsShotNeutral", 0xC629: "AsShotWhiteXY", 0xC62A: "BaselineExposure", 0xC62B: "BaselineNoise", 0xC62C: "BaselineSharpness", 0xC62D: "BayerGreenSplit", 0xC62E: "LinearResponseLimit", 0xC62F: "CameraSerialNumber", 0xC630: "LensInfo", 0xC631: "ChromaBlurRadius", 0xC632: "AntiAliasStrength", 0xC633: "ShadowScale", 0xC634: "DNGPrivateData", 0xC635: "MakerNoteSafety", 0xC640: "RawImageSegmentation", 0xC65A: "CalibrationIlluminant1", 0xC65B: "CalibrationIlluminant2", 0xC65C: "BestQualityScale", 0xC65D: "RawDataUniqueID", 0xC660: "AliasLayerMetadata", 0xC68B: "OriginalRawFileName", 0xC68C: "OriginalRawFileData", 0xC68D: "ActiveArea", 0xC68E: "MaskedAreas", 0xC68F: "AsShotICCProfile", 0xC690: "AsShotPreProfileMatrix", 0xC691: "CurrentICCProfile", 0xC692: "CurrentPreProfileMatrix", 0xC6BF: "ColorimetricReference", 0xC6F3: "CameraCalibrationSignature", 0xC6F4: "ProfileCalibrationSignature", 0xC6F6: "AsShotProfileName", 0xC6F7: "NoiseReductionApplied", 0xC6F8: "ProfileName", 0xC6F9: "ProfileHueSatMapDims", 0xC6FA: "ProfileHueSatMapData1", 0xC6FB: "ProfileHueSatMapData2", 0xC6FC: "ProfileToneCurve", 0xC6FD: "ProfileEmbedPolicy", 0xC6FE: "ProfileCopyright", 0xC714: "ForwardMatrix1", 0xC715: "ForwardMatrix2", 0xC716: "PreviewApplicationName", 0xC717: "PreviewApplicationVersion", 0xC718: "PreviewSettingsName", 0xC719: "PreviewSettingsDigest", 0xC71A: "PreviewColorSpace", 0xC71B: "PreviewDateTime", 0xC71C: "RawImageDigest", 0xC71D: "OriginalRawFileDigest", 0xC71E: "SubTileBlockSize", 0xC71F: "RowInterleaveFactor", 0xC725: "ProfileLookTableDims", 0xC726: "ProfileLookTableData", 0xC740: "OpcodeList1", 0xC741: "OpcodeList2", 0xC74E: "OpcodeList3", 0xC761: "NoiseProfile", 0xC763: "TimeCodes", 0xC764: "FrameRate", 0xC772: "TStop", 0xC789: "ReelName", 0xC791: "OriginalDefaultFinalSize", 0xC792: "OriginalBestQualitySize", 0xC793: "OriginalDefaultCropSize", 0xC7A1: "CameraLabel", 0xC7A3: "ProfileHueSatMapEncoding", 0xC7A4: "ProfileLookTableEncoding", 0xC7A5: "BaselineExposureOffset", 0xC7A6: "DefaultBlackRender", 0xC7A7: "NewRawImageDigest", 0xC7A8: "RawToPreviewGain", 0xC7B5: "DefaultUserCrop"}
T_EXIF = {0x829A: "ExposureTime", 0x829D: "FNumber", 0x8822: "ExposureProgram", 0x8824: "SpectralSensitivity", 0x8827: "ISO", 0x8828: "Opto-ElectricConvFactor", 0x8830: "SensitivityType", 0x8831: "StandardOutputSensitivity", 0x8832: "RecommendedExposureIndex", 0x8833: "ISOSpeed", 0x8834: "ISOSpeedLatitudeyyy", 0x8835: "ISOSpeedLatitudezzz", 0x9000: "ExifVersion", 0x9003: "DateTimeOriginal", 0x9004: "CreateDate", 0x9010: "OffsetTime", 0x9011: "OffsetTimeOriginal", 0x9012: "OffsetTimeDigitized", 0x9101: "ComponentsConfiguration", 0x9102: "CompressedBitsPerPixel", 0x9201: "ShutterSpeedValue", 0x9202: "ApertureValue", 0x9203: "BrightnessValue", 0x9204: "ExposureCompensation", 0x9205: "MaxApertureValue", 0x9206: "SubjectDistance", 0x9207: "MeteringMode", 0x9208: "LightSource", 0x9209: "Flash", 0x920A: "FocalLength", 0x9214: "SubjectArea", 0x927C: "MakerNote", 0x9286: "UserComment", 0x9290: "SubSecTime", 0x9291: "SubSecTimeOriginal", 0x9292: "SubSecTimeDigitized", 0xA000: "FlashpixVersion", 0xA001: "ColorSpace", 0xA002: "ExifImageWidth", 0xA003: "ExifImageHeight", 0xA004: "RelatedSoundFile", 0xA005: "InteropOffset", 0xA20B: "FlashEnergy", 0xA20C: "SpatialFrequencyResponse", 0xA20E: "FocalPlaneXResolution", 0xA20F: "FocalPlaneYResolution", 0xA210: "FocalPlaneResolutionUnit", 0xA214: "SubjectLocation", 0xA215: "ExposureIndex", 0xA217: "SensingMethod", 0xA300: "FileSource", 0xA301: "SceneType", 0xA302: "CFAPattern", 0xA401: "CustomRendered", 0xA402: "ExposureMode", 0xA403: "WhiteBalance", 0xA404: "DigitalZoomRatio", 0xA405: "FocalLengthIn35mmFormat", 0xA406: "SceneCaptureType", 0xA407: "GainControl", 0xA408: "Contrast", 0xA409: "Saturation", 0xA40A: "Sharpness", 0xA40B: "DeviceSettingDescription", 0xA40C: "SubjectDistanceRange", 0xA420: "ImageUniqueID", 0xA430: "CameraOwnerName", 0xA431: "BodySerialNumber", 0xA432: "LensSpecification", 0xA433: "LensMake", 0xA434: "LensModel", 0xA435: "LensSerialNumber", 0xA436: "ImageTitle", 0xA437: "Photographer", 0xA438: "ImageEditor", 0xA439: "CameraFirmware", 0xA43A: "RAWDevelopingSoftware", 0xA43B: "ImageEditingSoftware", 0xA43C: "MetadataEditingSoftware", 0xA460: "CompositeImage", 0xA461: "SourceImageNumberOfCompositeImage", 0xA462: "SourceExposureTimesOfCompositeImage", 0xA500: "Gamma"}
T_GPS = {0: "GPSVersionID", 1: "GPSLatitudeRef", 2: "GPSLatitude", 3: "GPSLongitudeRef", 4: "GPSLongitude", 5: "GPSAltitudeRef", 6: "GPSAltitude", 7: "GPSTimeStamp", 8: "GPSSatellites", 9: "GPSStatus", 10: "GPSMeasureMode", 11: "GPSDOP", 12: "GPSSpeedRef", 13: "GPSSpeed", 14: "GPSTrackRef", 15: "GPSTrack", 16: "GPSImgDirectionRef", 17: "GPSImgDirection", 18: "GPSMapDatum", 19: "GPSDestLatitudeRef", 20: "GPSDestLatitude", 21: "GPSDestLongitudeRef", 22: "GPSDestLongitude", 23: "GPSDestBearingRef", 24: "GPSDestBearing", 25: "GPSDestDistanceRef", 26: "GPSDestDistance", 27: "GPSProcessingMethod", 28: "GPSAreaInformation", 29: "GPSDateStamp", 30: "GPSDifferential", 31: "GPSHPositioningError"}
T_INTEROP = {1: "InteropIndex", 2: "InteropVersion", 0x1000: "RelatedImageFileFormat", 0x1001: "RelatedImageWidth", 0x1002: "RelatedImageHeight"}
ENUMS = {
    "Orientation": {1: "Horizontal (normal)", 2: "Mirror horizontal", 3: "Rotate 180", 4: "Mirror vertical", 5: "Mirror horizontal and rotate 270 CW", 6: "Rotate 90 CW", 7: "Mirror horizontal and rotate 90 CW", 8: "Rotate 270 CW"},
    "Compression": {1: "Uncompressed", 2: "CCITT 1D", 3: "T4/Group 3 Fax", 4: "T6/Group 4 Fax", 5: "LZW", 6: "JPEG (old-style)", 7: "JPEG", 8: "Adobe Deflate", 9: "JBIG B&W", 10: "JBIG Color", 32773: "PackBits", 32809: "Thunderscan", 32895: "IT8CTPAD", 32896: "IT8LW", 32897: "IT8MP", 32898: "IT8BL", 32908: "PixarFilm", 32909: "PixarLog", 32946: "Deflate", 34712: "JPEG 2000", 34713: "Nikon NEF Compressed", 34718: "JBIG2 TIFF FX", 34719: "Microsoft Document Imaging (MDI) Binary Level Codec", 34720: "MDI Progressive Transform Codec", 34721: "MDI Vector", 34887: "ESRI Lerc", 34888: "Lossy JPEG", 34889: "LZMA2", 34890: "Zstd", 34891: "WebP", 34892: "JPEG XR", 34925: "LZMA", 34926: "Zstandard", 34927: "WebP", 34933: "PNG", 34934: "JPEG XR"},
    "PhotometricInterpretation": {0: "WhiteIsZero", 1: "BlackIsZero", 2: "RGB", 3: "RGB Palette", 4: "Transparency Mask", 5: "CMYK", 6: "YCbCr", 8: "CIELab", 9: "ICCLab", 10: "ITULab", 32803: "Color Filter Array", 32844: "Pixar LogL", 32845: "Pixar LogLuv", 34892: "Linear Raw"},
    "PlanarConfiguration": {1: "Chunky", 2: "Planar"},
    "ResolutionUnit": {1: "None", 2: "inches", 3: "cm"},
    "FocalPlaneResolutionUnit": {1: "None", 2: "inches", 3: "cm", 4: "mm", 5: "um"},
    "YCbCrPositioning": {1: "Centered", 2: "Co-sited"},
    "ExposureProgram": {0: "Not Defined", 1: "Manual", 2: "Program AE", 3: "Aperture-priority AE", 4: "Shutter speed priority AE", 5: "Creative (Slow speed)", 6: "Action (High speed)", 7: "Portrait", 8: "Landscape", 9: "Bulb"},
    "MeteringMode": {0: "Unknown", 1: "Average", 2: "Center-weighted average", 3: "Spot", 4: "Multi-spot", 5: "Multi-segment", 6: "Partial", 255: "Other"},
    "LightSource": {0: "Unknown", 1: "Daylight", 2: "Fluorescent", 3: "Tungsten (Incandescent)", 4: "Flash", 9: "Fine Weather", 10: "Cloudy", 11: "Shade", 12: "Daylight Fluorescent", 13: "Day White Fluorescent", 14: "Cool White Fluorescent", 15: "White Fluorescent", 16: "Warm White Fluorescent", 17: "Standard Light A", 18: "Standard Light B", 19: "Standard Light C", 20: "D55", 21: "D65", 22: "D75", 23: "D50", 24: "ISO Studio Tungsten", 255: "Other"},
    "ColorSpace": {1: "sRGB", 2: "Adobe RGB", 65535: "Uncalibrated"},
    "SensingMethod": {1: "Not defined", 2: "One-chip color area", 3: "Two-chip color area", 4: "Three-chip color area", 5: "Color sequential area", 7: "Trilinear", 8: "Color sequential linear"},
    "FileSource": {1: "Film Scanner", 2: "Reflection Print Scanner", 3: "Digital Camera"},
    "SceneType": {1: "Directly photographed"},
    "CustomRendered": {0: "Normal", 1: "Custom", 2: "HDR (no original saved)", 3: "HDR (original saved)", 4: "Original (for HDR)", 6: "Panorama", 7: "Portrait HDR", 8: "Portrait"},
    "ExposureMode": {0: "Auto", 1: "Manual", 2: "Auto bracket"},
    "WhiteBalance": {0: "Auto", 1: "Manual"},
    "SceneCaptureType": {0: "Standard", 1: "Landscape", 2: "Portrait", 3: "Night"},
    "GainControl": {0: "None", 1: "Low gain up", 2: "High gain up", 3: "Low gain down", 4: "High gain down"},
    "Contrast": {0: "Normal", 1: "Low", 2: "High"},
    "Saturation": {0: "Normal", 1: "Low", 2: "High"},
    "Sharpness": {0: "Normal", 1: "Soft", 2: "Hard"},
    "SubjectDistanceRange": {0: "Unknown", 1: "Macro", 2: "Close", 3: "Distant"},
    "SensitivityType": {0: "Unknown", 1: "Standard Output Sensitivity", 2: "Recommended Exposure Index", 3: "ISO Speed", 4: "Standard Output Sensitivity and Recommended Exposure Index", 5: "Standard Output Sensitivity and ISO Speed", 6: "Recommended Exposure Index and ISO Speed", 7: "Standard Output Sensitivity, Recommended Exposure Index and ISO Speed"},
    "GPSAltitudeRef": {0: "Above Sea Level", 1: "Below Sea Level"},
    "GPSStatus": {"A": "Measurement Active", "V": "Measurement Void"},
    "GPSMeasureMode": {"2": "2-Dimensional Measurement", "3": "3-Dimensional Measurement"},
    "GPSSpeedRef": {"K": "km/h", "M": "mph", "N": "knots"},
    "GPSTrackRef": {"T": "True direction", "M": "Magnetic direction"},
    "GPSImgDirectionRef": {"T": "True direction", "M": "Magnetic direction"},
    "GPSDestBearingRef": {"T": "True direction", "M": "Magnetic direction"},
    "GPSDestDistanceRef": {"K": "Kilometers", "M": "Miles", "N": "Nautical Miles"},
    "GPSDifferential": {0: "No Correction", 1: "Differential Corrected"},
    "CompositeImage": {0: "Unknown", 1: "Not a Composite Image", 2: "General Composite Image", 3: "Composite Image Captured While Shooting"},
    "NewSubfileType": {0: "Full-resolution image", 1: "Reduced-resolution image", 2: "Single page of multi-page image", 3: "Single page of multi-page reduced-resolution image", 4: "Transparency mask", 8: "Depth map", 9: "Depth map of reduced-resolution image", 16: "Semantic mask"},
    "SubfileType": {1: "Full-resolution image", 2: "Reduced-resolution image", 3: "Single page of multi-page image"},
}

def add(group, key, value):
    if value is None or value == "" or value == [] or value == {}:
        return
    bucket = G.setdefault(group, {})
    if key in bucket:
        if isinstance(bucket[key], list):
            bucket[key].append(value)
        else:
            bucket[key] = [bucket[key], value]
    else:
        bucket[key] = value

def set_raw(key, value):
    if key not in RAW:
        RAW[key] = value

def human_size(n):
    units = ["B", "KiB", "MiB", "GiB"]
    size = float(n)
    idx = 0
    while size >= 1024 and idx < len(units) - 1:
        size /= 1024
        idx += 1
    if idx == 0:
        return str(n) + " bytes"
    return "%.2f %s (%d bytes)" % (size, units[idx], n)

def trim_num(x):
    if isinstance(x, int):
        return str(x)
    if x == float("inf"):
        return "inf"
    if x == float("-inf"):
        return "-inf"
    if abs(x - round(x)) < 0.0000001:
        return str(int(round(x)))
    return ("%.6f" % x).rstrip("0").rstrip(".")

def rat_float(v):
    if isinstance(v, tuple) and len(v) == 2:
        return v[0] / v[1] if v[1] else float("inf")
    if isinstance(v, (int, float)):
        return float(v)
    return None

def fmt_exposure(v):
    x = rat_float(v)
    if x is None:
        return str(v)
    if x <= 0:
        return trim_num(x)
    if x >= 1:
        return trim_num(x) + " s"
    denom = round(1 / x)
    if denom and abs(x - 1 / denom) < 0.0001:
        return "1/" + str(denom)
    return trim_num(x) + " s"

def printable_strings(data, minimum=4, limit=60):
    found = []
    seen = set()
    for match in re.finditer(rb"[\x20-\x7e]{%d,}" % minimum, data):
        text = match.group(0).decode("ascii", "ignore").strip()
        if len(text) >= minimum and text not in seen:
            seen.add(text)
            found.append(text)
            if len(found) >= limit:
                break
    return found

def decode_text(data):
    try:
        return data.decode("utf-8").strip("\x00 \t\r\n")
    except Exception:
        return data.decode("latin-1", "ignore").strip("\x00 \t\r\n")


def fmt_flash(v):
    if not isinstance(v, int):
        return str(v)
    fired = "Fired" if v & 1 else "Did not fire"
    ret = {0: "No return detection", 1: "Reserved", 2: "Return not detected", 3: "Return detected"}.get((v >> 1) & 3, "")
    mode = {0: "Unknown", 1: "Compulsory firing", 2: "Compulsory suppression", 3: "Auto mode"}.get((v >> 3) & 3, "")
    func = "No flash function" if v & 32 else "Flash function present"
    redeye = "Red-eye reduction" if v & 64 else "No red-eye reduction"
    return ", ".join([fired, ret, mode, func, redeye]) + " (0x%02X)" % v

def fmt_value(name, raw, typ=None):
    if raw is None:
        return ""
    if name == "Flash":
        return fmt_flash(raw if isinstance(raw, int) else (raw[0] if isinstance(raw, list) and raw else raw))
    if name in ENUMS:
        key = raw[0] if isinstance(raw, list) and len(raw) == 1 else raw
        if isinstance(key, bytes):
            key = key[0] if key else key
        if key in ENUMS[name]:
            return ENUMS[name][key]
        if isinstance(key, str) and key in ENUMS[name]:
            return ENUMS[name][key]
    if name == "ExposureTime":
        return fmt_exposure(raw)
    if name in ("FNumber", "MaxApertureValue"):
        x = rat_float(raw)
        if x is not None:
            if name == "MaxApertureValue":
                x = math.pow(2, x / 2)
            return "f/" + trim_num(round(x, 2))
    if name == "ApertureValue":
        x = rat_float(raw)
        if x is not None:
            return "f/" + trim_num(round(math.pow(2, x / 2), 2))
    if name == "ShutterSpeedValue":
        x = rat_float(raw)
        if x is not None:
            return fmt_exposure(math.pow(2, -x))
    if name in ("FocalLength", "FocalLengthIn35mmFormat"):
        x = rat_float(raw)
        if x is not None:
            return trim_num(round(x, 1)) + " mm"
    if name == "LensSpecification" and isinstance(raw, list):
        vals = [rat_float(v) for v in raw]
        if len(vals) >= 4 and all(v is not None for v in vals[:4]):
            return "%s-%s mm f/%s-%s" % (trim_num(vals[0]), trim_num(vals[1]), trim_num(round(vals[2], 1)), trim_num(round(vals[3], 1)))
    if name == "ExposureCompensation":
        x = rat_float(raw)
        if x is not None:
            return ("+" if x > 0 else "") + trim_num(round(x, 2)) + " EV"
    if name in ("BrightnessValue", "ExposureIndex", "Gamma", "CompressedBitsPerPixel", "DigitalZoomRatio"):
        x = rat_float(raw)
        if x is not None:
            return trim_num(round(x, 4))
    if name == "SubjectDistance":
        x = rat_float(raw)
        if x is not None:
            return trim_num(round(x, 3)) + " m"
    if name in ("XResolution", "YResolution", "FocalPlaneXResolution", "FocalPlaneYResolution"):
        x = rat_float(raw)
        if x is not None:
            return trim_num(round(x, 4))
    if name in ("GPSAltitude", "GPSSpeed", "GPSTrack", "GPSImgDirection", "GPSDestBearing", "GPSDestDistance", "GPSDOP", "GPSHPositioningError"):
        x = rat_float(raw)
        if x is not None:
            unit = {"GPSAltitude": " m", "GPSHPositioningError": " m"}.get(name, "")
            return trim_num(round(x, 4)) + unit
    if name in ("GPSLatitude", "GPSLongitude", "GPSDestLatitude", "GPSDestLongitude") and isinstance(raw, list):
        parts = [rat_float(v) for v in raw]
        if len(parts) >= 3 and all(p is not None for p in parts[:3]):
            return "%s deg %s' %s\"" % (trim_num(parts[0]), trim_num(parts[1]), trim_num(round(parts[2], 4)))
    if name == "GPSTimeStamp" and isinstance(raw, list):
        parts = [rat_float(v) for v in raw]
        if len(parts) >= 3:
            return "%02d:%02d:%s UTC" % (int(parts[0]), int(parts[1]), trim_num(round(parts[2], 3)))
    if name == "GPSVersionID" and isinstance(raw, (bytes, list)):
        vals = list(raw)
        return ".".join(str(v) for v in vals)
    if name in ("ExifVersion", "FlashpixVersion", "InteropVersion") and isinstance(raw, bytes):
        return decode_text(raw)
    if name == "ComponentsConfiguration" and isinstance(raw, bytes):
        labels = {0: "-", 1: "Y", 2: "Cb", 3: "Cr", 4: "R", 5: "G", 6: "B"}
        return " ".join(labels.get(b, str(b)) for b in raw)
    if name == "UserComment" and isinstance(raw, bytes):
        if raw.startswith(b"ASCII\x00\x00\x00"):
            return decode_text(raw[8:])
        if raw.startswith(b"UNICODE\x00"):
            try:
                return raw[8:].decode("utf-16-le", "ignore").strip("\x00 ")
            except Exception:
                return decode_text(raw[8:])
        if raw.startswith(b"JIS\x00\x00\x00\x00\x00"):
            return decode_text(raw[8:])
        return decode_text(raw)
    if name.startswith("XP") and isinstance(raw, bytes):
        try:
            return raw.decode("utf-16-le", "ignore").strip("\x00 ")
        except Exception:
            return decode_text(raw)
    if name in ("GPSProcessingMethod", "GPSAreaInformation") and isinstance(raw, bytes):
        if raw.startswith(b"ASCII\x00\x00\x00"):
            return decode_text(raw[8:])
        if raw.startswith(b"UNICODE\x00"):
            return raw[8:].decode("utf-16-le", "ignore").strip("\x00 ")
        return decode_text(raw)
    if isinstance(raw, bytes):
        text = decode_text(raw)
        if text and all(32 <= ord(c) < 127 or c in "\r\n\t" for c in text):
            return text
        preview = raw[:16].hex(" ")
        return "Binary data %d bytes%s" % (len(raw), (" (" + preview + " ...)") if preview else "")
    if isinstance(raw, tuple):
        x = rat_float(raw)
        return trim_num(round(x, 6)) if x is not None else str(raw)
    if isinstance(raw, list):
        if len(raw) > 24:
            shown = ", ".join(fmt_value(name, v, typ) for v in raw[:24])
            return shown + ", ... (%d values)" % len(raw)
        return ", ".join(fmt_value(name, v, typ) for v in raw)
    if isinstance(raw, float):
        return trim_num(round(raw, 6))
    return str(raw)

def decode_tiff_value(data, endian, typ, count, raw_bytes):
    fmt_map = {1: "B", 3: "H", 4: "I", 6: "b", 8: "h", 9: "i", 11: "f", 12: "d", 13: "I", 16: "Q", 17: "q", 18: "Q"}
    try:
        if typ == 2:
            return decode_text(raw_bytes)
        if typ in (7,):
            return raw_bytes
        if typ in (5, 10):
            code = "I" if typ == 5 else "i"
            vals = []
            for i in range(count):
                num, den = struct.unpack_from(endian + code + code, raw_bytes, i * 8)
                vals.append((num, den))
            return vals[0] if count == 1 else vals
        if typ in fmt_map:
            size = TYPE_SIZES[typ]
            vals = [struct.unpack_from(endian + fmt_map[typ], raw_bytes, i * size)[0] for i in range(count)]
            return vals[0] if count == 1 else vals
    except Exception:
        return raw_bytes
    return raw_bytes

def parse_ifd(data, offset, endian, context, depth=0):
    if depth > 6 or offset < 0 or offset + 2 > len(data):
        return 0
    if offset in ST.setdefault("visited_ifds", set()):
        return 0
    ST["visited_ifds"].add(offset)
    tag_map = {"IFD0": T_IFD0, "IFD1": T_IFD0, "Exif": T_EXIF, "GPS": T_GPS, "Interop": T_INTEROP}.get(context, T_IFD0)
    group = "GPS" if context == "GPS" else "EXIF"
    count = struct.unpack_from(endian + "H", data, offset)[0]
    if count > 512:
        add(group, context + "Warning", "Implausible IFD entry count %d at offset %d" % (count, offset))
        return 0
    pointers = []
    pos = offset + 2
    for i in range(count):
        entry = pos + i * 12
        if entry + 12 > len(data):
            break
        tag, typ, num = struct.unpack_from(endian + "HHI", data, entry)
        if typ not in TYPE_SIZES or num > 10000000:
            continue
        total = TYPE_SIZES[typ] * num
        value_field = data[entry + 8:entry + 12]
        if total <= 4:
            raw_bytes = value_field[:total]
            value_offset = entry + 8
        else:
            value_offset = struct.unpack_from(endian + "I", value_field, 0)[0]
            if value_offset + total > len(data):
                add(group, tag_map.get(tag, "Tag0x%04X" % tag), "Truncated value at offset %d (%d bytes claimed)" % (value_offset, total))
                continue
            raw_bytes = data[value_offset:value_offset + total]
        name = tag_map.get(tag, T_EXIF.get(tag, T_IFD0.get(tag, "Tag0x%04X" % tag)))
        raw = decode_tiff_value(data, endian, typ, num, raw_bytes)
        if tag == 0x8769 and context in ("IFD0", "IFD1"):
            pointers.append((int(raw) if isinstance(raw, int) else value_offset, "Exif"))
            continue
        if tag == 0x8825 and context in ("IFD0", "IFD1"):
            pointers.append((int(raw) if isinstance(raw, int) else value_offset, "GPS"))
            continue
        if tag == 0xA005 and context == "Exif":
            pointers.append((int(raw) if isinstance(raw, int) else value_offset, "Interop"))
            continue
        if tag == 0x014A:
            offsets = raw if isinstance(raw, list) else [raw]
            for sub in offsets:
                if isinstance(sub, int):
                    pointers.append((sub, "IFD0"))
            continue
        if name == "MakerNote" and isinstance(raw, bytes):
            ST["makernote"] = raw
            ST["makernote_offset"] = value_offset
            add("EXIF", "MakerNote", "Binary data %d bytes" % len(raw))
            continue
        if name == "InterColorProfile" and isinstance(raw, bytes):
            ST["icc_from_exif"] = raw
            add("EXIF", name, "Binary data %d bytes" % len(raw))
            continue
        if name in ("IPTC-NAA", "PhotoshopSettings", "ApplicationNotes") and isinstance(raw, bytes):
            ST.setdefault("embedded_blobs", []).append((name, raw))
            add("EXIF", name, "Binary data %d bytes" % len(raw))
            continue
        if context == "IFD1" and name == "JPEGInterchangeFormat" and isinstance(raw, int):
            ST["thumb_offset"] = raw
        if context == "IFD1" and name == "JPEGInterchangeFormatLength" and isinstance(raw, int):
            ST["thumb_length"] = raw
        display_name = name
        if context == "IFD1" and name in ("ImageWidth", "ImageHeight", "Compression", "XResolution", "YResolution", "ResolutionUnit"):
            display_name = "Thumbnail" + name
        set_raw(name, raw)
        if context == "IFD1":
            set_raw("Thumbnail" + name, raw)
        add(group, display_name, fmt_value(name, raw, typ))
    next_pos = pos + count * 12
    next_offset = struct.unpack_from(endian + "I", data, next_pos)[0] if next_pos + 4 <= len(data) else 0
    for ptr, ctx in pointers:
        parse_ifd(data, ptr, endian, ctx, depth + 1)
    return next_offset

def parse_tiff(data, source="EXIF"):
    if len(data) < 8:
        return False
    if data[:2] == b"II":
        endian = "<"
    elif data[:2] == b"MM":
        endian = ">"
    else:
        return False
    magic = struct.unpack_from(endian + "H", data, 2)[0]
    if magic == 43:
        add("EXIF", "TIFFWarning", "BigTIFF (magic 43) detected in " + source + "; deep IFD parsing not attempted")
        return True
    if magic != 42:
        return False
    ST["tiff_endian"] = "Little-endian (II)" if endian == "<" else "Big-endian (MM)"
    ST["tiff_data"] = data
    first = struct.unpack_from(endian + "I", data, 4)[0]
    offset = first
    index = 0
    while offset and index < 4:
        context = "IFD0" if index == 0 else "IFD1"
        offset = parse_ifd(data, offset, endian, context)
        index += 1
    return True

def dms_to_decimal(raw, ref):
    if not isinstance(raw, list) or len(raw) < 3:
        return None
    parts = [rat_float(v) for v in raw[:3]]
    if any(p is None for p in parts):
        return None
    value = parts[0] + parts[1] / 60 + parts[2] / 3600
    if str(ref).upper() in ("S", "W"):
        value = -value
    return value

def decimal_to_dms(value, positive, negative):
    ref = positive if value >= 0 else negative
    total = abs(value)
    degrees = int(total)
    minutes_float = (total - degrees) * 60
    minutes = int(minutes_float)
    seconds = (minutes_float - minutes) * 60
    return "%d deg %d' %.4f\" %s" % (degrees, minutes, seconds, ref)
def finalize_gps():
    lat = dms_to_decimal(RAW.get("GPSLatitude"), RAW.get("GPSLatitudeRef", "N"))
    lon = dms_to_decimal(RAW.get("GPSLongitude"), RAW.get("GPSLongitudeRef", "E"))
    if lat is None and "xmp_lat" in ST:
        lat = ST["xmp_lat"]
    if lon is None and "xmp_lon" in ST:
        lon = ST["xmp_lon"]
    if lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180:
        ST["gps_lat"] = lat
        ST["gps_lon"] = lon
        add("GPS", "GPSPosition", "%.6f, %.6f" % (lat, lon))
        add("GPS", "GPSLatitudeDecimal", "%.6f" % lat)
        add("GPS", "GPSLongitudeDecimal", "%.6f" % lon)
        add("GPS", "GPSLatitudeDMS", decimal_to_dms(lat, "N", "S"))
        add("GPS", "GPSLongitudeDMS", decimal_to_dms(lon, "E", "W"))
        add("GPS", "GoogleMaps", "https://www.google.com/maps?q=%.6f,%.6f" % (lat, lon))
        add("GPS", "OpenStreetMap", "https://www.openstreetmap.org/?mlat=%.6f&mlon=%.6f&zoom=16" % (lat, lon))
    dest_lat = dms_to_decimal(RAW.get("GPSDestLatitude"), RAW.get("GPSDestLatitudeRef", "N"))
    dest_lon = dms_to_decimal(RAW.get("GPSDestLongitude"), RAW.get("GPSDestLongitudeRef", "E"))
    if dest_lat is not None and dest_lon is not None:
        add("GPS", "GPSDestPosition", "%.6f, %.6f" % (dest_lat, dest_lon))
    alt = rat_float(RAW.get("GPSAltitude"))
    if alt is not None:
        if RAW.get("GPSAltitudeRef") == 1:
            alt = -alt
        ST["gps_alt"] = alt
        add("GPS", "GPSAltitudeMeters", trim_num(round(alt, 2)) + " m")
    speed = rat_float(RAW.get("GPSSpeed"))
    if speed is not None:
        ref = str(RAW.get("GPSSpeedRef", "K"))
        kmh = speed * {"K": 1, "M": 1.609344, "N": 1.852}.get(ref, 1)
        add("GPS", "GPSSpeedKmh", trim_num(round(kmh, 2)) + " km/h")
    if RAW.get("GPSDateStamp") and isinstance(RAW.get("GPSTimeStamp"), list):
        add("GPS", "GPSDateTime", str(RAW["GPSDateStamp"]).replace(":", "-", 2) + " " + fmt_value("GPSTimeStamp", RAW["GPSTimeStamp"]))

NS_PREFIX = {"http://purl.org/dc/elements/1.1/": "dc", "http://ns.adobe.com/xap/1.0/": "xmp", "http://ns.adobe.com/xap/1.0/mm/": "xmpMM", "http://ns.adobe.com/photoshop/1.0/": "photoshop", "http://ns.adobe.com/exif/1.0/": "exif", "http://ns.adobe.com/tiff/1.0/": "tiff", "http://ns.adobe.com/xap/1.0/sType/ResourceEvent": "stEvt", "http://ns.adobe.com/xap/1.0/sType/ResourceRef": "stRef", "http://ns.adobe.com/camera-raw-settings/1.0/": "crs", "http://ns.adobe.com/lightroom/1.0/": "lr", "http://ns.adobe.com/xmp/1.0/DynamicMedia/": "xmpDM", "http://iptc.org/std/Iptc4xmpCore/1.0/xmlns/": "Iptc4xmpCore", "http://iptc.org/std/Iptc4xmpExt/2008-02-29/": "Iptc4xmpExt", "http://ns.google.com/photos/1.0/panorama/": "GPano", "http://ns.google.com/photos/1.0/camera/": "GCamera", "http://ns.apple.com/faceinfo/1.0/": "apple-fi", "http://ns.microsoft.com/photo/1.2/": "MP", "http://ns.adobe.com/xap/1.0/rights/": "xmpRights", "http://ns.adobe.com/xap/1.0/g/": "xmpG", "http://ns.adobe.com/xap/1.0/g/img/": "xmpGImg", "http://ns.adobe.com/xap/1.0/sType/Dimensions": "stDim", "http://ns.adobe.com/exif/1.0/aux/": "aux", "http://ns.adobe.com/illustrator/1.0/": "illustrator", "http://ns.adobe.com/pdf/1.3/": "pdf", "http://purl.org/dc/terms/": "dcterms", "http://www.w3.org/1999/02/22-rdf-syntax-ns": "rdf", "adobe:ns:meta/": "x"}

def split_qname(tag):
    if tag.startswith("{"):
        uri, local = tag[1:].split("}", 1)
        return NS_PREFIX.get(uri, uri.rstrip("/").rsplit("/", 1)[-1]), local
    if ":" in tag:
        return tag.split(":", 1)
    return "", tag

def parse_xmp_coord(text):
    if not text:
        return None
    m = re.match(r"\s*(\d+(?:\.\d+)?)[,\s]+(\d+(?:\.\d+)?)\s*([NSEW])\s*$", str(text), re.I)
    if m:
        value = float(m.group(1)) + float(m.group(2)) / 60
        if m.group(3).upper() in ("S", "W"):
            value = -value
        return value
    m = re.match(r"\s*(-?\d+(?:\.\d+)?)\s*([NSEW])?\s*$", str(text), re.I)
    if m:
        value = float(m.group(1))
        if m.group(2) and m.group(2).upper() in ("S", "W"):
            value = -abs(value)
        return value
    return None

def parse_xmp(data):
    text = data.decode("utf-8", "ignore")
    add("XMP", "XMPPacketSize", human_size(len(data)))
    start = text.find("<")
    packet = text[start:] if start >= 0 else text
    fields = {}
    history = []
    try:
        root = ET.fromstring(packet.encode("utf-8"))
    except Exception:
        root = None
    if root is not None:
        for elem in root.iter():
            prefix, local = split_qname(elem.tag)
            for attr, value in elem.attrib.items():
                aprefix, alocal = split_qname(attr)
                if alocal in ("about", "parseType", "lang", "resource", "nodeID", "datatype"):
                    continue
                key = (aprefix + ":" + alocal) if aprefix else alocal
                if prefix == "rdf" and local == "li" or alocal in ("action", "when", "softwareAgent", "changed", "instanceID"):
                    continue
                fields.setdefault(key, [])
                if value not in fields[key]:
                    fields[key].append(value)
            if local == "History":
                for li in elem.iter():
                    lprefix, llocal = split_qname(li.tag)
                    if llocal != "li":
                        continue
                    event = {}
                    for attr, value in li.attrib.items():
                        aprefix, alocal = split_qname(attr)
                        event[alocal] = value
                    for child in li:
                        cprefix, clocal = split_qname(child.tag)
                        if child.text and child.text.strip():
                            event[clocal] = child.text.strip()
                    if event:
                        history.append(event)
                continue
            if local in ("RDF", "Description", "Alt", "Bag", "Seq", "xmpmeta", "li"):
                continue
            items = []
            for li in elem.iter():
                lprefix, llocal = split_qname(li.tag)
                if llocal == "li" and li.text and li.text.strip():
                    items.append(li.text.strip())
            value = "; ".join(items) if items else (elem.text.strip() if elem.text and elem.text.strip() else "")
            if value:
                key = (prefix + ":" + local) if prefix else local
                fields.setdefault(key, [])
                if value not in fields[key]:
                    fields[key].append(value)
    else:
        patterns = {"dc:title": r"<dc:title>.*?<rdf:li[^>]*>([^<]+)", "dc:creator": r"<dc:creator>.*?<rdf:li[^>]*>([^<]+)", "dc:description": r"<dc:description>.*?<rdf:li[^>]*>([^<]+)", "xmp:CreateDate": r"CreateDate[\"=>\s]+([0-9T:\-+.:]+)", "xmp:ModifyDate": r"ModifyDate[\"=>\s]+([0-9T:\-+.:]+)", "xmp:CreatorTool": r"CreatorTool[\"=>\s]+([^\"<]+)", "photoshop:Headline": r"Headline[\"=>\s]+([^\"<]+)"}
        for key, pattern in patterns.items():
            m = re.search(pattern, text, re.S)
            if m:
                fields[key] = [m.group(1).strip()]
        add("XMP", "XMPParseNote", "XML parser failed; regex fallback used")
    priority = ["dc:title", "dc:creator", "dc:description", "dc:subject", "dc:rights", "xmp:CreateDate", "xmp:ModifyDate", "xmp:MetadataDate", "xmp:CreatorTool", "xmp:Label", "xmp:Rating", "xmpMM:DocumentID", "xmpMM:OriginalDocumentID", "xmpMM:InstanceID", "xmpMM:DerivedFrom", "photoshop:Headline", "photoshop:Credit", "photoshop:Source", "photoshop:CaptionWriter", "photoshop:AuthorsPosition", "photoshop:City", "photoshop:State", "photoshop:Country", "photoshop:DateCreated", "photoshop:Instructions", "photoshop:TransmissionReference", "exif:GPSLatitude", "exif:GPSLongitude", "exif:GPSAltitude", "exif:DateTimeOriginal", "exif:PixelXDimension", "exif:PixelYDimension", "tiff:Make", "tiff:Model", "tiff:Software", "tiff:Artist", "tiff:Copyright", "tiff:ImageDescription", "tiff:Orientation", "aux:Lens", "aux:LensSerialNumber", "aux:SerialNumber", "aux:ImageNumber", "crs:Version", "crs:AlreadyApplied", "Iptc4xmpCore:CreatorContactInfo", "Iptc4xmpCore:IntellectualGenre", "Iptc4xmpCore:Scene", "Iptc4xmpCore:SubjectCode", "xmpRights:Marked", "xmpRights:WebStatement", "GPano:ProjectionType", "GPano:UsePanoramaViewer", "GCamera:HDRPlusMakeNote", "pdf:Producer"]
    ordered = [k for k in priority if k in fields] + [k for k in sorted(fields) if k not in priority]
    for key in ordered[:120]:
        add("XMP", key, "; ".join(fields[key]))
    ST["xmp_fields"] = fields
    if history:
        ST["xmp_history"] = history
        for i, event in enumerate(history, 1):
            parts = []
            for label in ("action", "when", "softwareAgent", "changed", "instanceID"):
                if event.get(label):
                    parts.append(label + "=" + event[label])
            add("XMP", "History[%d]" % i, ", ".join(parts))
    lat = parse_xmp_coord("; ".join(fields.get("exif:GPSLatitude", [])))
    lon = parse_xmp_coord("; ".join(fields.get("exif:GPSLongitude", [])))
    if lat is not None:
        ST["xmp_lat"] = lat
    if lon is not None:
        ST["xmp_lon"] = lon

IPTC_TAGS = {(1, 0): "EnvelopeRecordVersion", (1, 5): "Destination", (1, 20): "FileFormat", (1, 22): "FileVersion", (1, 30): "ServiceIdentifier", (1, 40): "EnvelopeNumber", (1, 50): "ProductID", (1, 60): "EnvelopePriority", (1, 70): "DateSent", (1, 80): "TimeSent", (1, 90): "CodedCharacterSet", (1, 100): "UniqueObjectName", (1, 120): "ARMIdentifier", (1, 122): "ARMVersion", (2, 0): "ApplicationRecordVersion", (2, 3): "ObjectTypeReference", (2, 4): "ObjectAttributeReference", (2, 5): "ObjectName", (2, 7): "EditStatus", (2, 8): "EditorialUpdate", (2, 10): "Urgency", (2, 12): "SubjectReference", (2, 15): "Category", (2, 20): "SupplementalCategories", (2, 22): "FixtureIdentifier", (2, 25): "Keywords", (2, 26): "ContentLocationCode", (2, 27): "ContentLocationName", (2, 30): "ReleaseDate", (2, 35): "ReleaseTime", (2, 37): "ExpirationDate", (2, 38): "ExpirationTime", (2, 40): "SpecialInstructions", (2, 42): "ActionAdvised", (2, 45): "ReferenceService", (2, 47): "ReferenceDate", (2, 50): "ReferenceNumber", (2, 55): "DateCreated", (2, 60): "TimeCreated", (2, 62): "DigitalCreationDate", (2, 63): "DigitalCreationTime", (2, 65): "OriginatingProgram", (2, 70): "ProgramVersion", (2, 75): "ObjectCycle", (2, 80): "Byline", (2, 85): "BylineTitle", (2, 90): "City", (2, 92): "SubLocation", (2, 95): "ProvinceState", (2, 100): "CountryCode", (2, 101): "CountryName", (2, 103): "TransmissionReference", (2, 105): "Headline", (2, 110): "Credit", (2, 115): "Source", (2, 116): "CopyrightNotice", (2, 118): "Contact", (2, 120): "CaptionAbstract", (2, 121): "LocalCaption", (2, 122): "WriterEditor", (2, 125): "RasterizedCaption", (2, 130): "ImageType", (2, 131): "ImageOrientation", (2, 135): "LanguageIdentifier", (3, 0): "NewsPhotoRecordVersion", (3, 10): "IPTCPictureNumber", (3, 20): "IPTCImageWidth", (3, 30): "IPTCImageHeight", (3, 40): "PixelSize", (7, 0): "PreObjectDataRecordVersion", (7, 10): "SizeMode", (7, 20): "MaxSubfileSize", (7, 90): "ObjectDataSizeAnnounced", (7, 95): "MaximumObjectDataSize", (8, 0): "ObjectDataRecordVersion", (9, 0): "PostObjectDataRecordVersion", (9, 10): "ConfirmedObjectDataSize"}

def parse_iptc(data):
    pos = 0
    found = 0
    while pos + 5 <= len(data):
        idx = data.find(b"\x1c", pos)
        if idx < 0 or idx + 5 > len(data):
            break
        record = data[idx + 1]
        dataset = data[idx + 2]
        length = struct.unpack_from(">H", data, idx + 3)[0]
        pos = idx + 5
        if length & 0x8000:
            len_bytes = length & 0x7FFF
            if len_bytes > 4 or pos + len_bytes > len(data):
                break
            length = int.from_bytes(data[pos:pos + len_bytes], "big")
            pos += len_bytes
        if length > len(data) - pos:
            break
        raw = data[pos:pos + length]
        pos += length
        name = IPTC_TAGS.get((record, dataset), "IPTC-%d:%d" % (record, dataset))
        if (record, dataset) in ((2, 0), (1, 0), (2, 130), (2, 131)):
            value = str(int.from_bytes(raw, "big")) if raw else ""
        elif (record, dataset) in ((2, 55), (2, 62), (2, 30), (2, 37), (1, 70)) and len(raw) == 8:
            text = decode_text(raw)
            value = text[:4] + "-" + text[4:6] + "-" + text[6:8] if text.isdigit() else text
        elif (record, dataset) in ((2, 60), (2, 63), (2, 35), (2, 38), (1, 80)) and len(raw) >= 6:
            text = decode_text(raw)
            value = text[:2] + ":" + text[2:4] + ":" + text[4:6] + text[6:] if text[:6].isdigit() else text
        else:
            value = decode_text(raw)
        if value:
            add("IPTC", name, value)
            found += 1
    return found

def parse_photoshop_irb(data):
    if data.startswith(b"Photoshop 3.0\x00"):
        pos = 14
    elif data.startswith(b"Adobe_Photoshop2.5:"):
        pos = data.find(b"8BIM")
        if pos < 0:
            return
    else:
        pos = 0
    resources = []
    while pos + 11 <= len(data):
        sig = data[pos:pos + 4]
        if sig not in (b"8BIM", b"PHUT", b"AgHg", b"DCSR"):
            nxt = data.find(b"8BIM", pos + 1)
            if nxt < 0:
                break
            pos = nxt
            continue
        resource_id = struct.unpack_from(">H", data, pos + 4)[0]
        name_len = data[pos + 6]
        name_start = pos + 7
        name = decode_text(data[name_start:name_start + name_len]) if name_len else ""
        size_pos = name_start + name_len
        if (1 + name_len) % 2:
            size_pos += 1
        if size_pos + 4 > len(data):
            break
        size = struct.unpack_from(">I", data, size_pos)[0]
        body_start = size_pos + 4
        body = data[body_start:body_start + size]
        resources.append("0x%04X%s (%d bytes)" % (resource_id, (" " + name) if name else "", size))
        if resource_id == 0x0404:
            parse_iptc(body)
        elif resource_id == 0x0409 and len(body) > 28:
            thumb = body[28:]
            if thumb[:2] == b"\xff\xd8":
                ST.setdefault("ps_thumb", thumb)
                add("IPTC", "PhotoshopThumbnail", human_size(len(thumb)))
        elif resource_id == 0x040F:
            ST.setdefault("icc_from_ps", body)
        elif resource_id in (0x0422, 0x0423):
            ST.setdefault("embedded_blobs", []).append(("PhotoshopEXIF", body))
        pos = body_start + size + (size % 2)
    if resources:
        add("IPTC", "PhotoshopIRBResources", ", ".join(resources[:30]))

def parse_icc(data):
    if len(data) < 132:
        add("ICC", "ICCProfileSize", human_size(len(data)))
        return
    add("ICC", "ICCProfileSize", human_size(len(data)))
    declared = struct.unpack_from(">I", data, 0)[0]
    add("ICC", "ICCDeclaredSize", human_size(declared))
    add("ICC", "ICCCMMType", decode_text(data[4:8]))
    version = data[8]
    add("ICC", "ICCVersion", "%d.%d.%d" % (version, (data[9] >> 4) & 15, data[9] & 15))
    add("ICC", "ICCDeviceClass", decode_text(data[12:16]))
    add("ICC", "ICCColorSpace", decode_text(data[16:20]))
    add("ICC", "ICCProfileConnectionSpace", decode_text(data[20:24]))
    try:
        stamp = struct.unpack_from(">6H", data, 24)
        add("ICC", "ICCDateTime", "%04d-%02d-%02d %02d:%02d:%02d" % stamp)
    except Exception:
        pass
    add("ICC", "ICCManufacturer", decode_text(data[48:52]))
    add("ICC", "ICCModel", decode_text(data[52:56]))
    add("ICC", "ICCRenderingIntent", str(struct.unpack_from(">I", data, 64)[0]))
    try:
        count = struct.unpack_from(">I", data, 128)[0]
    except Exception:
        count = 0
    tags = []
    for i in range(min(count, 128)):
        entry = 132 + i * 12
        if entry + 12 > len(data):
            break
        sig = decode_text(data[entry:entry + 4])
        offset, size = struct.unpack_from(">II", data, entry + 4)
        tags.append(sig)
        body = data[offset:offset + size] if offset + size <= len(data) else b""
        if sig in ("desc", "cprt", "dmnd", "dmdd", "vued", "targ") and body:
            value = ""
            if body[:4] == b"desc" and len(body) > 12:
                length = struct.unpack_from(">I", body, 8)[0]
                value = decode_text(body[12:12 + max(length - 1, 0)])
            elif body[:4] == b"mluc" and len(body) >= 28:
                rec_count, rec_size = struct.unpack_from(">II", body, 8)
                if rec_count and rec_size >= 12 and len(body) >= 16 + rec_size:
                    str_len, str_off = struct.unpack_from(">II", body, 16 + 4)
                    raw = body[str_off:str_off + str_len]
                    try:
                        value = raw.decode("utf-16-be", "ignore").strip("\x00 ")
                    except Exception:
                        value = decode_text(raw)
            elif body[:4] == b"text":
                value = decode_text(body[8:])
            else:
                strings = printable_strings(body, 4, 4)
                value = strings[0] if strings else ""
            label = {"desc": "ICCProfileDescription", "cprt": "ICCCopyright", "dmnd": "ICCDeviceManufacturerDesc", "dmdd": "ICCDeviceModelDesc", "vued": "ICCViewingConditionsDesc", "targ": "ICCCharTarget"}.get(sig, "ICC-" + sig)
            if value:
                add("ICC", label, value)
        elif sig in ("wtpt", "bkpt", "rXYZ", "gXYZ", "bXYZ", "lumi") and len(body) >= 20:
            vals = []
            for j in range(3):
                raw = struct.unpack_from(">i", body, 8 + j * 4)[0]
                vals.append(trim_num(round(raw / 65536, 5)))
            add("ICC", "ICC-" + sig, ", ".join(vals))
    if tags:
        add("ICC", "ICCTags", ", ".join(tags))

MAKERNOTE_SIGS = [(b"FUJIFILM", "Fujifilm"), (b"OLYMPUS", "Olympus"), (b"OM SYSTEM", "OM System"), (b"Panasonic", "Panasonic"), (b"PENTAX", "Pentax"), (b"Apple iOS", "Apple"), (b"Apple", "Apple"), (b"Samsung", "Samsung"), (b"SAMSUNG", "Samsung"), (b"Nikon", "Nikon"), (b"SONY DSC", "Sony"), (b"SONY", "Sony"), (b"Canon", "Canon"), (b"DJI", "DJI"), (b"GoPro", "GoPro"), (b"LEICA", "Leica"), (b"Sigma", "Sigma"), (b"Kodak", "Kodak"), (b"KONICA MINOLTA", "Konica Minolta"), (b"MINOLTA", "Minolta"), (b"RICOH", "Ricoh"), (b"CASIO", "Casio"), (b"AOC", "Pentax"), (b"QVC", "Casio"), (b"GE", "GE"), (b"HP", "HP")]
MAKE_HINTS = [("canon", "Canon"), ("nikon", "Nikon"), ("sony", "Sony"), ("fuji", "Fujifilm"), ("olympus", "Olympus"), ("om digital", "OM System"), ("panasonic", "Panasonic"), ("pentax", "Pentax"), ("ricoh", "Ricoh"), ("apple", "Apple"), ("samsung", "Samsung"), ("dji", "DJI"), ("gopro", "GoPro"), ("leica", "Leica"), ("sigma", "Sigma"), ("hasselblad", "Hasselblad"), ("phase one", "Phase One"), ("xiaomi", "Xiaomi"), ("huawei", "Huawei"), ("google", "Google"), ("oneplus", "OnePlus"), ("oppo", "OPPO"), ("vivo", "vivo"), ("motorola", "Motorola"), ("lg", "LG"), ("nokia", "Nokia"), ("kodak", "Kodak"), ("casio", "Casio")]

def parse_makernote(data):
    if not data:
        return
    add("MakerNotes", "MakerNoteSize", human_size(len(data)))
    add("MakerNotes", "MakerNoteHeader", data[:24].hex(" "))
    vendor = None
    head = data[:64]
    for sig, name in MAKERNOTE_SIGS:
        if sig in head:
            vendor = name
            add("MakerNotes", "MakerNoteSignature", sig.decode("ascii", "ignore"))
            break
    if not vendor:
        make = str(RAW.get("Make", "")).lower()
        for hint, name in MAKE_HINTS:
            if hint in make:
                vendor = name
                break
    if vendor:
        add("MakerNotes", "MakerNoteVendor", vendor)
        ST["makernote_vendor"] = vendor
    else:
        add("MakerNotes", "MakerNoteVendor", "Unknown (no known signature in first 64 bytes)")
    if data[:2] in (b"II", b"MM") and len(data) > 8:
        endian = "<" if data[:2] == b"II" else ">"
        try:
            first = struct.unpack_from(endian + "I", data, 4)[0]
            if 0 < first < len(data) - 2:
                count = struct.unpack_from(endian + "H", data, first)[0]
                if 0 < count < 512:
                    add("MakerNotes", "MakerNoteIFDEntries", str(count))
                    tags = []
                    for i in range(min(count, 40)):
                        entry = first + 2 + i * 12
                        if entry + 12 <= len(data):
                            tag, typ, num = struct.unpack_from(endian + "HHI", data, entry)
                            tags.append("0x%04X/%s x%d" % (tag, TYPE_NAMES.get(typ, str(typ)), num))
                    if tags:
                        add("MakerNotes", "MakerNoteTags", ", ".join(tags))
        except Exception:
            pass
    strings = printable_strings(data, 4, 80)
    interesting = [s for s in strings if re.search(r"serial|firmware|version|lens|model|owner|artist|copyright|date|time|iso|shutter|aperture|focus|battery|temperature|image|canon|nikon|sony|fuji|apple|samsung|dji", s, re.I)]
    if interesting:
        add("MakerNotes", "MakerNoteInterestingStrings", " | ".join(interesting[:24]))
    rest = [s for s in strings if s not in interesting]
    if rest:
        add("MakerNotes", "MakerNoteStrings", " | ".join(rest[:24]))
    add("MakerNotes", "MakerNoteNote", "Vendor sub-tags are proprietary; signature, size and printable strings reported, deep vendor decoding not attempted")

JPEG_MARKERS = {0xC0: "SOF0 Baseline DCT", 0xC1: "SOF1 Extended Sequential DCT", 0xC2: "SOF2 Progressive DCT", 0xC3: "SOF3 Lossless", 0xC4: "DHT", 0xC5: "SOF5 Differential Sequential", 0xC6: "SOF6 Differential Progressive", 0xC7: "SOF7 Differential Lossless", 0xC8: "JPG Reserved", 0xC9: "SOF9 Extended Sequential Arithmetic", 0xCA: "SOF10 Progressive Arithmetic", 0xCB: "SOF11 Lossless Arithmetic", 0xCC: "DAC", 0xCD: "SOF13 Differential Sequential Arithmetic", 0xCE: "SOF14 Differential Progressive Arithmetic", 0xCF: "SOF15 Differential Lossless Arithmetic", 0xD8: "SOI", 0xD9: "EOI", 0xDA: "SOS", 0xDB: "DQT", 0xDC: "DNL", 0xDD: "DRI", 0xDE: "DHP", 0xDF: "EXP", 0xE0: "APP0", 0xE1: "APP1", 0xE2: "APP2", 0xE3: "APP3", 0xE4: "APP4", 0xE5: "APP5", 0xE6: "APP6", 0xE7: "APP7", 0xE8: "APP8", 0xE9: "APP9", 0xEA: "APP10", 0xEB: "APP11", 0xEC: "APP12", 0xED: "APP13", 0xEE: "APP14", 0xEF: "APP15", 0xFE: "COM"}
STD_LUM_QTABLE = [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62, 18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92, 49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99]
ZIGZAG = [0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63]

def quant_fingerprint(table):
    if not table or len(table) != 64:
        return None
    if all(v == 1 for v in table):
        return "All-ones quantization table: quality 100 / lossless-style export (e.g. Photoshop maximum quality or re-save)"
    raster = [0] * 64
    for zig_index, raster_index in enumerate(ZIGZAG):
        raster[raster_index] = table[zig_index]
    best = None
    for quality in range(1, 101):
        scale = 5000 // quality if quality < 50 else 200 - quality * 2
        error = 0
        for i in range(64):
            expected = max(1, min(255, (STD_LUM_QTABLE[i] * scale + 50) // 100))
            error += abs(expected - raster[i])
        if best is None or error < best[1]:
            best = (quality, error)
    if best and best[1] <= 64:
        return "Matches IJG/libjpeg standard luminance table at approx quality %d (total abs error %d); typical of libjpeg-based encoders, cameras and many editors" % best
    if best:
        return "Non-standard quantization table (closest IJG quality %d, total abs error %d); custom encoder table, often camera firmware or Photoshop-style export" % best
    return None

def jpeg_dimensions(data):
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return None
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            nxt = data.find(b"\xff", pos)
            if nxt < 0:
                return None
            pos = nxt
            continue
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        if marker == 0xDA or marker == 0xD9:
            return None
        length = struct.unpack_from(">H", data, pos + 2)[0]
        body = data[pos + 4:pos + 2 + length]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF) and len(body) >= 6:
            height, width = struct.unpack_from(">HH", body, 1)
            return width, height
        pos += 2 + length
    return None

def parse_jpeg(data):
    pos = 2
    segments = []
    icc_parts = {}
    icc_total = 0
    xmp_parts = []
    qtables = []
    sof_seen = False
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            nxt = data.find(b"\xff", pos)
            if nxt < 0:
                break
            pos = nxt
            continue
        marker = data[pos + 1]
        if marker == 0xFF:
            pos += 1
            continue
        if marker in (0x01,) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        if marker == 0xD9:
            segments.append("EOI")
            pos += 2
            break
        if pos + 4 > len(data):
            break
        length = struct.unpack_from(">H", data, pos + 2)[0]
        if length < 2 or pos + 2 + length > len(data) + 2:
            add("JPEG", "JPEGWarning", "Truncated segment 0xFF%02X at offset %d" % (marker, pos))
            break
        body = data[pos + 4:pos + 2 + length]
        name = JPEG_MARKERS.get(marker, "Marker0xFF%02X" % marker)
        segments.append("%s (%d bytes)" % (name, length + 2))
        if marker == 0xDA:
            if body:
                comps = []
                for i in range(body[0]):
                    if 1 + i * 2 + 1 < len(body):
                        comps.append(str(body[1 + i * 2]))
                add("JPEG", "SOSComponents", ", ".join(comps))
                if len(body) >= 1 + body[0] * 2 + 3:
                    tail = body[1 + body[0] * 2:1 + body[0] * 2 + 3]
                    add("JPEG", "SpectralSelection", "Ss=%d Se=%d Ah/Al=%d/%d" % (tail[0], tail[1], tail[2] >> 4, tail[2] & 15))
            scan_start = pos + 2 + length
            eoi = data.rfind(b"\xff\xd9")
            if eoi > scan_start:
                add("JPEG", "CompressedScanSize", human_size(eoi - scan_start))
                trailing = len(data) - (eoi + 2)
                if trailing > 0:
                    add("JPEG", "TrailingDataAfterEOI", human_size(trailing) + " (possible appended file or embedded payload)")
                    ST["trailing_bytes"] = trailing
            break
        elif marker == 0xE0 and body.startswith(b"JFIF\x00") and len(body) >= 14:
            add("JPEG", "JFIFVersion", "%d.%02d" % (body[5], body[6]))
            units = {0: "None", 1: "inches", 2: "cm"}.get(body[7], str(body[7]))
            xdens, ydens = struct.unpack_from(">HH", body, 8)
            add("JPEG", "JFIFResolution", "%dx%d %s" % (xdens, ydens, units))
            add("JPEG", "JFIFThumbnailSize", "%dx%d" % (body[12], body[13]))
            if body[12] and body[13] and len(body) >= 14 + body[12] * body[13] * 3:
                add("JPEG", "JFIFThumbnail", "RGB thumbnail %d bytes" % (body[12] * body[13] * 3))
        elif marker == 0xE0 and body.startswith(b"JFXX\x00"):
            add("JPEG", "JFXXExtension", "Extension code %d, %s" % (body[5] if len(body) > 5 else -1, human_size(len(body))))
        elif marker == 0xE1 and body.startswith(b"Exif\x00\x00"):
            ST["has_exif"] = True
            parse_tiff(body[6:], "JPEG APP1 EXIF")
        elif marker == 0xE1 and body.startswith(b"http://ns.adobe.com/xap/1.0/\x00"):
            xmp_parts.append(body[29:])
        elif marker == 0xE1 and body.startswith(b"http://ns.adobe.com/xmp/extension/\x00"):
            add("XMP", "XMPExtensionSegment", human_size(len(body)))
            guid = body[35:67] if len(body) > 67 else b""
            if guid:
                add("XMP", "XMPExtensionGUID", decode_text(guid))
            if len(body) > 75:
                xmp_parts.append(body[75:])
        elif marker == 0xE2 and body.startswith(b"ICC_PROFILE\x00") and len(body) > 14:
            seq, total = body[12], body[13]
            icc_parts[seq] = body[14:]
            icc_total = total
        elif marker == 0xE2 and body.startswith(b"MP Extension\x00"):
            add("JPEG", "MPExtension", "Multi-Picture Format segment, " + human_size(len(body)))
            ST["mp_extension"] = True
        elif marker == 0xED:
            if body.startswith(b"Photoshop 3.0\x00") or b"8BIM" in body[:32]:
                parse_photoshop_irb(body)
            elif b"\x1c" in body:
                parse_iptc(body)
            else:
                add("IPTC", "APP13Segment", human_size(len(body)) + ", strings: " + " | ".join(printable_strings(body, 4, 8)))
        elif marker == 0xEE and body.startswith(b"Adobe"):
            if len(body) >= 12:
                add("JPEG", "AdobeAPP14Version", str(struct.unpack_from(">H", body, 5)[0]))
                add("JPEG", "AdobeColorTransform", {0: "Unknown (RGB or CMYK)", 1: "YCbCr", 2: "YCCK"}.get(body[11], str(body[11])))
                flags = struct.unpack_from(">HH", body, 7)
                add("JPEG", "AdobeFlags", "0x%04X 0x%04X" % flags)
        elif marker == 0xFE:
            add("JPEG", "JPEGComment", decode_text(body))
        elif marker == 0xDB:
            offset = 0
            while offset < len(body):
                pq = body[offset] >> 4
                tq = body[offset] & 15
                offset += 1
                count = 64
                if pq == 0:
                    table = list(body[offset:offset + 64])
                    offset += 64
                else:
                    table = [struct.unpack_from(">H", body, offset + i * 2)[0] for i in range(64) if offset + i * 2 + 2 <= len(body)]
                    offset += 128
                qtables.append((tq, table))
                add("JPEG", "QuantizationTable%d" % tq, ", ".join(str(v) for v in table[:16]) + ", ...")
            ST["qtables"] = qtables
        elif marker == 0xC4:
            tables = []
            offset = 0
            while offset < len(body):
                tc = body[offset] >> 4
                th = body[offset] & 15
                counts = body[offset + 1:offset + 17]
                symbols = sum(counts)
                tables.append("%s%d (%d symbols)" % ("AC" if tc else "DC", th, symbols))
                offset += 17 + symbols
            add("JPEG", "HuffmanTables", ", ".join(tables))
        elif marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            if len(body) >= 6:
                precision = body[0]
                height, width = struct.unpack_from(">HH", body, 1)
                components = body[5]
                ST["width"] = width
                ST["height"] = height
                ST["progressive"] = marker == 0xC2
                add("File", "ImageWidth", str(width))
                add("File", "ImageHeight", str(height))
                add("JPEG", "EncodingProcess", name)
                add("JPEG", "BitsPerSample", str(precision))
                add("JPEG", "ColorComponents", str(components))
                sampling = []
                for i in range(components):
                    base = 6 + i * 3
                    if base + 2 < len(body):
                        sampling.append("ID%d %dx%d Q%d" % (body[base], body[base + 1] >> 4, body[base + 1] & 15, body[base + 2]))
                if sampling:
                    add("JPEG", "ComponentSampling", ", ".join(sampling))
                sof_seen = True
        elif marker == 0xDD and len(body) >= 2:
            add("JPEG", "RestartInterval", str(struct.unpack_from(">H", body, 0)[0]))
        elif marker in (0xE3, 0xE4, 0xE5, 0xE6, 0xE7, 0xE8, 0xE9, 0xEA, 0xEB, 0xEC, 0xEF):
            strings = printable_strings(body, 4, 6)
            label = decode_text(body[:32]).split("\x00")[0] if body else ""
            add("JPEG", name + "Segment", human_size(len(body)) + ((": " + " | ".join(strings)) if strings else ""))
            if b"\x1c\x02" in body:
                parse_iptc(body)
        pos += 2 + length
    if segments:
        add("JPEG", "SegmentInventory", " -> ".join(segments))
    if icc_parts:
        icc = b"".join(icc_parts[k] for k in sorted(icc_parts))
        add("JPEG", "ICCProfileSegments", "%d of %d" % (len(icc_parts), icc_total or len(icc_parts)))
        parse_icc(icc)
    if xmp_parts:
        parse_xmp(b"".join(xmp_parts))
    if qtables:
        guess = quant_fingerprint(qtables[0][1])
        if guess:
            ST["quant_guess"] = guess
            add("JPEG", "QuantizationFingerprint", guess)
    return sof_seen

def extract_thumbnail(local_path):
    thumb = None
    source = None
    tiff = ST.get("tiff_data")
    offset = ST.get("thumb_offset")
    length = ST.get("thumb_length")
    if tiff and isinstance(offset, int) and isinstance(length, int) and 0 <= offset < len(tiff) and length > 0:
        candidate = tiff[offset:offset + length]
        if candidate[:2] == b"\xff\xd8":
            thumb = candidate
            source = "EXIF IFD1 JPEGInterchangeFormat"
    if thumb is None and ST.get("ps_thumb"):
        thumb = ST["ps_thumb"]
        source = "Photoshop IRB thumbnail"
    if thumb is None:
        return
    ST["thumb_bytes"] = thumb
    add("Thumbnail", "ThumbnailSource", source)
    add("Thumbnail", "ThumbnailSize", human_size(len(thumb)))
    dims = jpeg_dimensions(thumb)
    if dims:
        ST["thumb_width"], ST["thumb_height"] = dims
        add("Thumbnail", "ThumbnailDimensions", "%dx%d" % dims)
    if local_path:
        stem, ext = os.path.splitext(local_path)
        out_path = stem + "_thumb.jpg"
        try:
            with open(out_path, "wb") as handle:
                handle.write(thumb)
            add("Thumbnail", "ThumbnailExtractedTo", out_path)
            ST["thumb_path"] = out_path
        except Exception as exc:
            add("Thumbnail", "ThumbnailExtractError", str(exc))
    else:
        add("Thumbnail", "ThumbnailExtractedTo", "Not saved (remote image, no local file)")

def parse_png(data):
    pos = 8
    chunks = []
    idat_total = 0
    color_types = {0: "Grayscale", 2: "RGB", 3: "Palette", 4: "Grayscale+Alpha", 6: "RGBA"}
    while pos + 12 <= len(data):
        length = struct.unpack_from(">I", data, pos)[0]
        ctype = data[pos + 4:pos + 8].decode("latin-1")
        body = data[pos + 8:pos + 8 + length]
        crc_stored = struct.unpack_from(">I", data, pos + 8 + length)[0] if pos + 12 + length <= len(data) else None
        crc_ok = crc_stored == (zlib.crc32(data[pos + 4:pos + 8 + length]) & 0xFFFFFFFF) if crc_stored is not None else False
        chunks.append("%s (%d bytes%s)" % (ctype, length, "" if crc_ok else ", CRC mismatch"))
        if ctype == "IHDR" and len(body) >= 13:
            width, height = struct.unpack_from(">II", body, 0)
            ST["width"] = width
            ST["height"] = height
            add("File", "ImageWidth", str(width))
            add("File", "ImageHeight", str(height))
            add("PNG", "BitDepth", str(body[8]))
            add("PNG", "ColorType", color_types.get(body[9], str(body[9])))
            add("PNG", "CompressionMethod", str(body[10]))
            add("PNG", "FilterMethod", str(body[11]))
            add("PNG", "Interlace", "Adam7" if body[12] == 1 else "None")
        elif ctype == "PLTE":
            add("PNG", "PaletteEntries", str(len(body) // 3))
        elif ctype == "tRNS":
            add("PNG", "Transparency", human_size(len(body)))
        elif ctype == "IDAT":
            idat_total += length
        elif ctype == "IEND":
            trailing = len(data) - (pos + 12 + length)
            if trailing > 0:
                add("PNG", "TrailingDataAfterIEND", human_size(trailing))
                ST["trailing_bytes"] = trailing
            pos += 12 + length
            break
        elif ctype in ("tEXt", "zTXt", "iTXt"):
            try:
                if ctype == "tEXt":
                    key, value = body.split(b"\x00", 1)
                    add("PNG", "Text:" + decode_text(key), decode_text(value))
                    ST.setdefault("png_text", {})[decode_text(key)] = decode_text(value)
                elif ctype == "zTXt":
                    key, rest = body.split(b"\x00", 1)
                    value = zlib.decompress(rest[1:]) if len(rest) > 1 else b""
                    add("PNG", "Text:" + decode_text(key), decode_text(value))
                    ST.setdefault("png_text", {})[decode_text(key)] = decode_text(value)
                else:
                    parts = body.split(b"\x00", 3)
                    key = decode_text(parts[0])
                    compressed = parts[1][0] if len(parts) > 1 and parts[1] else 0
                    rest = parts[3] if len(parts) > 3 else b""
                    lang_trans = rest.split(b"\x00", 1)
                    value_bytes = lang_trans[1] if len(lang_trans) > 1 else b""
                    if compressed:
                        value_bytes = zlib.decompress(value_bytes)
                    value = value_bytes.decode("utf-8", "ignore").strip("\x00 ")
                    if key.lower() in ("xml:com.adobe.xmp", "xmp"):
                        parse_xmp(value_bytes)
                    else:
                        add("PNG", "Text:" + key, value)
                        ST.setdefault("png_text", {})[key] = value
            except Exception as exc:
                add("PNG", ctype + "Error", str(exc))
        elif ctype == "eXIf":
            ST["has_exif"] = True
            tiff = body[6:] if body.startswith(b"Exif\x00\x00") else body
            parse_tiff(tiff, "PNG eXIf")
        elif ctype == "iCCP":
            try:
                name, rest = body.split(b"\x00", 1)
                add("PNG", "ICCProfileName", decode_text(name))
                if len(rest) > 1:
                    parse_icc(zlib.decompress(rest[1:]))
            except Exception as exc:
                add("PNG", "iCCPError", str(exc))
        elif ctype == "tIME" and len(body) >= 7:
            year = struct.unpack_from(">H", body, 0)[0]
            add("PNG", "ModifyDate", "%04d-%02d-%02d %02d:%02d:%02d UTC" % (year, body[2], body[3], body[4], body[5], body[6]))
        elif ctype == "pHYs" and len(body) >= 9:
            ppux, ppuy = struct.unpack_from(">II", body, 0)
            unit = body[8]
            if unit == 1:
                add("PNG", "PixelsPerUnit", "%dx%d per meter (%.1f x %.1f dpi)" % (ppux, ppuy, ppux * 0.0254, ppuy * 0.0254))
            else:
                add("PNG", "PixelsPerUnit", "%dx%d (unit unknown, aspect only)" % (ppux, ppuy))
        elif ctype == "gAMA" and len(body) >= 4:
            add("PNG", "Gamma", trim_num(struct.unpack_from(">I", body, 0)[0] / 100000))
        elif ctype == "cHRM" and len(body) >= 32:
            vals = [struct.unpack_from(">I", body, i * 4)[0] / 100000 for i in range(8)]
            labels = ["WhitePointX", "WhitePointY", "RedX", "RedY", "GreenX", "GreenY", "BlueX", "BlueY"]
            add("PNG", "Chromaticities", ", ".join(labels[i] + "=" + trim_num(round(vals[i], 5)) for i in range(8)))
        elif ctype == "sRGB" and body:
            add("PNG", "RenderingIntent", {0: "Perceptual", 1: "Relative Colorimetric", 2: "Saturation", 3: "Absolute Colorimetric"}.get(body[0], str(body[0])))
        elif ctype == "sBIT":
            add("PNG", "SignificantBits", ", ".join(str(b) for b in body))
        elif ctype == "bKGD":
            add("PNG", "BackgroundColor", body.hex(" "))
        elif ctype == "hIST":
            add("PNG", "HistogramEntries", str(len(body) // 2))
        elif ctype == "acTL" and len(body) >= 8:
            frames, loops = struct.unpack_from(">II", body, 0)
            add("PNG", "AnimationFrames", str(frames))
            add("PNG", "AnimationLoops", str(loops) if loops else "Infinite")
            ST["frames"] = frames
        elif ctype in ("fcTL", "fdAT"):
            ST["apng_parts"] = ST.get("apng_parts", 0) + 1
        elif ctype == "oFFs" and len(body) >= 9:
            xoff, yoff = struct.unpack_from(">ii", body, 0)
            add("PNG", "ImageOffset", "%d,%d unit=%d" % (xoff, yoff, body[8]))
        elif ctype == "pCAL":
            add("PNG", "PixelCalibration", " | ".join(printable_strings(body, 3, 8)))
        elif ctype == "sPLT":
            add("PNG", "SuggestedPalette", human_size(len(body)))
        elif ctype == "sTER" and body:
            add("PNG", "StereoMode", {0: "Cross-fuse", 1: "Diverging-fuse"}.get(body[0], str(body[0])))
        pos += 12 + length
    if idat_total:
        add("PNG", "IDATTotalSize", human_size(idat_total))
    if chunks:
        add("PNG", "ChunkInventory", " -> ".join(chunks))

def parse_webp(data):
    if len(data) < 12:
        return
    riff_size = struct.unpack_from("<I", data, 4)[0] + 8
    add("WebP", "RIFFSize", human_size(riff_size))
    pos = 12
    chunks = []
    frames = 0
    while pos + 8 <= len(data):
        ctype = data[pos:pos + 4].decode("latin-1")
        length = struct.unpack_from("<I", data, pos + 4)[0]
        body = data[pos + 8:pos + 8 + length]
        chunks.append("%s (%d bytes)" % (ctype, length))
        if ctype == "VP8 " and len(body) >= 10:
            if body[3:6] == b"\x9d\x01\x2a":
                width = struct.unpack_from("<H", body, 6)[0] & 0x3FFF
                height = struct.unpack_from("<H", body, 8)[0] & 0x3FFF
                xscale = struct.unpack_from("<H", body, 6)[0] >> 14
                yscale = struct.unpack_from("<H", body, 8)[0] >> 14
                ST["width"] = width
                ST["height"] = height
                add("File", "ImageWidth", str(width))
                add("File", "ImageHeight", str(height))
                add("WebP", "Encoding", "Lossy VP8")
                add("WebP", "Scale", "%dx%d" % (xscale, yscale))
        elif ctype == "VP8L" and len(body) >= 5:
            bits = struct.unpack_from("<I", body, 1)[0]
            width = (bits & 0x3FFF) + 1
            height = ((bits >> 14) & 0x3FFF) + 1
            alpha = (bits >> 28) & 1
            version = (bits >> 29) & 7
            ST["width"] = width
            ST["height"] = height
            add("File", "ImageWidth", str(width))
            add("File", "ImageHeight", str(height))
            add("WebP", "Encoding", "Lossless VP8L")
            add("WebP", "AlphaUsed", "Yes" if alpha else "No")
            add("WebP", "VP8LVersion", str(version))
        elif ctype == "VP8X" and len(body) >= 10:
            flags = body[0]
            width = int.from_bytes(body[4:7], "little") + 1
            height = int.from_bytes(body[7:10], "little") + 1
            ST["width"] = width
            ST["height"] = height
            add("File", "ImageWidth", str(width))
            add("File", "ImageHeight", str(height))
            add("WebP", "Encoding", "Extended VP8X")
            features = []
            if flags & 0x20:
                features.append("ICC")
            if flags & 0x10:
                features.append("Alpha")
            if flags & 0x08:
                features.append("EXIF")
            if flags & 0x04:
                features.append("XMP")
            if flags & 0x02:
                features.append("Animation")
            add("WebP", "VP8XFeatures", ", ".join(features) if features else "None")
        elif ctype == "EXIF":
            ST["has_exif"] = True
            tiff = body[6:] if body.startswith(b"Exif\x00\x00") else body
            parse_tiff(tiff, "WebP EXIF")
        elif ctype == "XMP ":
            parse_xmp(body)
        elif ctype == "ICCP":
            parse_icc(body)
        elif ctype == "ANIM" and len(body) >= 6:
            add("WebP", "AnimationBackground", body[:4].hex(" "))
            add("WebP", "AnimationLoops", str(struct.unpack_from("<H", body, 4)[0]))
        elif ctype == "ANMF":
            frames += 1
            if len(body) >= 16:
                fx = int.from_bytes(body[0:3], "little") * 2
                fy = int.from_bytes(body[3:6], "little") * 2
                fw = int.from_bytes(body[6:9], "little") + 1
                fh = int.from_bytes(body[9:12], "little") + 1
                duration = int.from_bytes(body[12:15], "little")
                if frames <= 5:
                    add("WebP", "Frame%d" % frames, "x=%d y=%d %dx%d duration=%dms" % (fx, fy, fw, fh, duration))
        elif ctype == "ALPH":
            add("WebP", "AlphaChunk", human_size(len(body)))
        pos += 8 + length + (length % 2)
    if frames:
        add("WebP", "AnimationFrames", str(frames))
        ST["frames"] = frames
    if chunks:
        add("WebP", "ChunkInventory", " -> ".join(chunks))

def parse_gif(data):
    if len(data) < 13:
        return
    add("GIF", "GIFVersion", decode_text(data[:6]))
    width, height = struct.unpack_from("<HH", data, 6)
    ST["width"] = width
    ST["height"] = height
    add("File", "ImageWidth", str(width))
    add("File", "ImageHeight", str(height))
    packed = data[10]
    add("GIF", "GlobalColorTable", "Yes" if packed & 0x80 else "No")
    if packed & 0x80:
        add("GIF", "ColorResolution", str(((packed >> 4) & 7) + 1) + " bits")
        add("GIF", "GlobalColorTableSize", str(2 ** ((packed & 7) + 1)) + " colors")
    add("GIF", "BackgroundColorIndex", str(data[11]))
    add("GIF", "PixelAspectRatio", str(data[12]))
    pos = 13
    if packed & 0x80:
        pos += 3 * (2 ** ((packed & 7) + 1))
    frames = 0
    delays = []
    comments = []
    apps = []
    def skip_subblocks(p):
        while p < len(data):
            size = data[p]
            p += 1
            if size == 0:
                break
            p += size
        return p
    def read_subblocks(p):
        out = b""
        while p < len(data):
            size = data[p]
            p += 1
            if size == 0:
                break
            out += data[p:p + size]
            p += size
        return out, p
    while pos < len(data):
        marker = data[pos]
        if marker == 0x3B:
            add("GIF", "Trailer", "Present at offset %d" % pos)
            trailing = len(data) - pos - 1
            if trailing > 0:
                add("GIF", "TrailingDataAfterTrailer", human_size(trailing))
            break
        elif marker == 0x2C and pos + 10 <= len(data):
            frames += 1
            left, top, fw, fh = struct.unpack_from("<HHHH", data, pos + 1)
            ipacked = data[pos + 9]
            if frames <= 5:
                add("GIF", "Frame%d" % frames, "x=%d y=%d %dx%d interlaced=%s" % (left, top, fw, fh, "Yes" if ipacked & 0x40 else "No"))
            pos += 10
            if ipacked & 0x80:
                pos += 3 * (2 ** ((ipacked & 7) + 1))
            if pos < len(data):
                add("GIF", "LZWMinimumCodeSize", str(data[pos])) if frames == 1 else None
                pos += 1
                pos = skip_subblocks(pos)
        elif marker == 0x21 and pos + 2 <= len(data):
            label = data[pos + 1]
            if label == 0xF9:
                body, pos = read_subblocks(pos + 2)
                if len(body) >= 4:
                    delays.append(struct.unpack_from("<H", body, 1)[0] * 10)
                    if len(delays) == 1:
                        add("GIF", "DisposalMethod", str((body[0] >> 2) & 7))
                        add("GIF", "TransparentColorFlag", "Yes" if body[0] & 1 else "No")
            elif label == 0xFE:
                body, pos = read_subblocks(pos + 2)
                comments.append(decode_text(body))
            elif label == 0xFF:
                body, pos = read_subblocks(pos + 2)
                apps.append(decode_text(body[:11]))
                if b"NETSCAPE2.0" in body and len(body) >= 14:
                    add("GIF", "AnimationLoops", str(struct.unpack_from("<H", body, 12)[0]) if len(body) >= 14 else "Unknown")
            elif label == 0x01:
                body, pos = read_subblocks(pos + 2)
                add("GIF", "PlainTextExtension", decode_text(body[12:]) if len(body) > 12 else decode_text(body))
            else:
                body, pos = read_subblocks(pos + 2)
        else:
            add("GIF", "GIFWarning", "Unknown block 0x%02X at offset %d" % (marker, pos))
            break
    add("GIF", "FrameCount", str(frames))
    ST["frames"] = frames
    if delays:
        add("GIF", "FrameDelaysMs", ", ".join(str(d) for d in delays[:20]))
        add("GIF", "TotalDurationMs", str(sum(delays)))
    for comment in comments:
        add("GIF", "GIFComment", comment)
    if apps:
        add("GIF", "ApplicationExtensions", ", ".join(apps))

def parse_bmp(data):
    if len(data) < 26:
        return
    file_size = struct.unpack_from("<I", data, 2)[0]
    data_offset = struct.unpack_from("<I", data, 10)[0]
    dib_size = struct.unpack_from("<I", data, 14)[0]
    add("BMP", "DeclaredFileSize", human_size(file_size))
    add("BMP", "PixelDataOffset", str(data_offset))
    add("BMP", "DIBHeaderSize", str(dib_size))
    dib_names = {12: "BITMAPCOREHEADER", 40: "BITMAPINFOHEADER", 52: "BITMAPV2INFOHEADER", 56: "BITMAPV3INFOHEADER", 108: "BITMAPV4HEADER", 124: "BITMAPV5HEADER"}
    add("BMP", "DIBHeaderType", dib_names.get(dib_size, "Unknown"))
    if dib_size == 12 and len(data) >= 26:
        width, height, planes, bpp = struct.unpack_from("<HHHH", data, 18)
        ST["width"] = width
        ST["height"] = height
        add("File", "ImageWidth", str(width))
        add("File", "ImageHeight", str(height))
        add("BMP", "Planes", str(planes))
        add("BMP", "BitsPerPixel", str(bpp))
    elif dib_size >= 40 and len(data) >= 54:
        width, height = struct.unpack_from("<ii", data, 18)
        planes, bpp = struct.unpack_from("<HH", data, 26)
        compression, image_size = struct.unpack_from("<II", data, 30)
        xppm, yppm = struct.unpack_from("<ii", data, 38)
        colors_used, colors_important = struct.unpack_from("<II", data, 46)
        ST["width"] = abs(width)
        ST["height"] = abs(height)
        add("File", "ImageWidth", str(abs(width)))
        add("File", "ImageHeight", str(abs(height)))
        add("BMP", "TopDown", "Yes" if height < 0 else "No")
        add("BMP", "Planes", str(planes))
        add("BMP", "BitsPerPixel", str(bpp))
        add("BMP", "Compression", {0: "BI_RGB (uncompressed)", 1: "BI_RLE8", 2: "BI_RLE4", 3: "BI_BITFIELDS", 4: "BI_JPEG", 5: "BI_PNG"}.get(compression, str(compression)))
        add("BMP", "ImageDataSize", human_size(image_size))
        if xppm or yppm:
            add("BMP", "Resolution", "%dx%d pixels/meter (%.1f x %.1f dpi)" % (xppm, yppm, xppm * 0.0254, yppm * 0.0254))
        add("BMP", "ColorsUsed", str(colors_used))
        add("BMP", "ColorsImportant", str(colors_important))
        if dib_size >= 108 and len(data) >= 14 + 108:
            masks = struct.unpack_from("<IIII", data, 54)
            add("BMP", "ChannelMasks", ", ".join("0x%08X" % m for m in masks))
            add("BMP", "ColorSpaceType", decode_text(data[70:74]))
        if dib_size >= 124 and len(data) >= 14 + 124:
            add("BMP", "ICCProfileOffset", str(struct.unpack_from("<I", data, 122)[0]))
            add("BMP", "ICCProfileSize", human_size(struct.unpack_from("<I", data, 126)[0]))

CONTAINER_BOXES = {"moov", "trak", "mdia", "minf", "stbl", "edts", "dinf", "udta", "meta", "iprp", "ipco", "ipma", "iinf", "moof", "traf", "mfra", "sinf", "schi", "stsd", "ilst", "----"}

def parse_boxes(data, start, end, path="", depth=0):
    boxes = []
    pos = start
    count = 0
    while pos + 8 <= end and count < 512:
        size = struct.unpack_from(">I", data, pos)[0]
        btype_raw = data[pos + 4:pos + 8]
        btype = btype_raw.decode("latin-1")
        header = 8
        if size == 1 and pos + 16 <= end:
            size = struct.unpack_from(">Q", data, pos + 8)[0]
            header = 16
        elif size == 0:
            size = end - pos
        if size < header or pos + size > end + 8:
            break
        box_end = min(pos + size, end)
        full_path = (path + "/" + btype) if path else btype
        boxes.append((full_path, btype, pos + header, box_end))
        if btype in CONTAINER_BOXES and depth < 8:
            child_start = pos + header
            if btype == "meta":
                child_start += 4
            elif btype == "stsd":
                child_start += 8
            elif btype == "iinf":
                version = data[child_start] if child_start < box_end else 0
                child_start += 6 if version == 0 else 8
            boxes.extend(parse_boxes(data, child_start, box_end, full_path, depth + 1))
        pos += size
        count += 1
        if size == 0:
            break
    return boxes

def mac_epoch_text(seconds):
    try:
        dt = datetime(1904, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=seconds)
        return dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    except Exception:
        return str(seconds)

def parse_ftyp(data, boxes, group):
    for path, btype, start, end in boxes:
        if btype == "ftyp" and end - start >= 8:
            add(group, "MajorBrand", decode_text(data[start:start + 4]))
            add(group, "MinorVersion", str(struct.unpack_from(">I", data, start + 4)[0]))
            brands = [decode_text(data[i:i + 4]) for i in range(start + 8, end - 3, 4)]
            if brands:
                add(group, "CompatibleBrands", ", ".join(brands))
            return brands
    return []

def parse_heic(data):
    boxes = parse_boxes(data, 0, len(data))
    ST["boxes"] = boxes
    brands = parse_ftyp(data, boxes, "HEIF")
    types = [b[1] for b in boxes]
    add("HEIF", "BoxTree", " -> ".join("%s (%d bytes)" % (path, end - start + 8) for path, btype, start, end in boxes[:60]))
    for required in ("meta", "iinf", "iloc", "iprp", "ipco", "mdat"):
        add("HEIF", "Has" + required.upper() + "Box", "Yes" if required in types else "No")
    if any(b in brands for b in ("avif", "avis")):
        add("HEIF", "FormatFamily", "AVIF")
    elif any(b in brands for b in ("heic", "heix", "heim", "heis")):
        add("HEIF", "FormatFamily", "HEIC")
    elif any(b in brands for b in ("mif1", "mif2", "msf1", "hevc", "hevx")):
        add("HEIF", "FormatFamily", "HEIF")
    items = {}
    for path, btype, start, end in boxes:
        body = data[start:end]
        if btype == "hdlr" and len(body) >= 12:
            add("HEIF", "HandlerType", decode_text(body[8:12]))
            name = decode_text(body[24:]) if len(body) > 24 else ""
            if name:
                add("HEIF", "HandlerName", name)
        elif btype == "ispe" and len(body) >= 12:
            width, height = struct.unpack_from(">II", body, 4)
            if width and height and "width" not in ST:
                ST["width"] = width
                ST["height"] = height
                add("File", "ImageWidth", str(width))
                add("File", "ImageHeight", str(height))
            add("HEIF", "ImageSpatialExtents", "%dx%d" % (width, height))
        elif btype == "irot" and body:
            add("HEIF", "ImageRotation", str((body[0] & 3) * 90) + " degrees CCW")
        elif btype == "colr" and len(body) >= 4:
            add("HEIF", "ColourType", decode_text(body[:4]))
            if body[:4] == b"prof" and len(body) > 4:
                parse_icc(body[4:])
            elif body[:4] == b"nclx" and len(body) >= 11:
                primaries, transfer, matrix = struct.unpack_from(">HHH", body, 4)
                add("HEIF", "ColourPrimaries", str(primaries))
                add("HEIF", "TransferCharacteristics", str(transfer))
                add("HEIF", "MatrixCoefficients", str(matrix))
        elif btype == "pixi" and len(body) >= 5:
            add("HEIF", "PixelInformation", "channels=%d bits=%s" % (body[4], ", ".join(str(b) for b in body[5:5 + body[4]])))
        elif btype == "infe" and len(body) >= 8:
            version = body[0]
            try:
                if version >= 2:
                    item_id = struct.unpack_from(">H", body, 4)[0] if version == 2 else struct.unpack_from(">I", body, 4)[0]
                    type_off = 8 if version == 2 else 10
                    item_type = decode_text(body[type_off:type_off + 4])
                    item_name = decode_text(body[type_off + 4:].split(b"\x00")[0])
                else:
                    item_id = struct.unpack_from(">H", body, 4)[0]
                    item_type = "unknown"
                    item_name = decode_text(body[8:].split(b"\x00")[0]) if len(body) > 8 else ""
                items[item_id] = (item_type, item_name)
                add("HEIF", "Item%d" % item_id, item_type + ((" " + item_name) if item_name else ""))
            except Exception:
                pass
        elif btype == "pitm" and len(body) >= 6:
            version = body[0]
            primary = struct.unpack_from(">H", body, 4)[0] if version == 0 else struct.unpack_from(">I", body, 4)[0] if len(body) >= 8 else None
            if primary is not None:
                add("HEIF", "PrimaryItemID", str(primary))
    exif_item_ids = [item_id for item_id, info in items.items() if info[0].lower() == "exif"]
    if exif_item_ids:
        add("HEIF", "ExifItemIDs", ", ".join(str(i) for i in exif_item_ids))
    for path, btype, start, end in boxes:
        if btype != "iloc":
            continue
        body = data[start:end]
        if len(body) < 8:
            continue
        version = body[0]
        offset_size = body[4] >> 4
        length_size = body[4] & 15
        base_offset_size = body[5] >> 4
        index_size = body[5] & 15 if version in (1, 2) else 0
        pos = 6
        try:
            if version < 2:
                item_count = struct.unpack_from(">H", body, pos)[0]
                pos += 2
            else:
                item_count = struct.unpack_from(">I", body, pos)[0]
                pos += 4
            add("HEIF", "IlocItemCount", str(item_count))
            add("HEIF", "IlocSizes", "offset=%d length=%d base=%d index=%d" % (offset_size, length_size, base_offset_size, index_size))
            for _ in range(min(item_count, 256)):
                if version < 2:
                    item_id = struct.unpack_from(">H", body, pos)[0]
                    pos += 2
                else:
                    item_id = struct.unpack_from(">I", body, pos)[0]
                    pos += 4
                construction = 0
                if version in (1, 2):
                    construction = struct.unpack_from(">H", body, pos)[0] & 15
                    pos += 2
                data_reference = struct.unpack_from(">H", body, pos)[0]
                pos += 2
                base_offset = int.from_bytes(body[pos:pos + base_offset_size], "big") if base_offset_size else 0
                pos += base_offset_size
                extent_count = struct.unpack_from(">H", body, pos)[0]
                pos += 2
                extents = []
                for _e in range(extent_count):
                    if version in (1, 2) and index_size:
                        pos += index_size
                    ext_offset = int.from_bytes(body[pos:pos + offset_size], "big") if offset_size else 0
                    pos += offset_size
                    ext_length = int.from_bytes(body[pos:pos + length_size], "big") if length_size else 0
                    pos += length_size
                    extents.append((base_offset + ext_offset, ext_length))
                if item_id in exif_item_ids and construction == 0 and extents:
                    blob = b"".join(data[off:off + ln] for off, ln in extents if 0 <= off < len(data))
                    add("HEIF", "ExifItemSize", human_size(len(blob)))
                    tiff = blob
                    if len(blob) > 4:
                        skip = struct.unpack_from(">I", blob, 0)[0]
                        if 0 <= skip < len(blob) - 4 and blob[4 + skip:6 + skip] in (b"II", b"MM"):
                            tiff = blob[4 + skip:]
                        elif blob[:6] == b"Exif\x00\x00":
                            tiff = blob[6:]
                    ST["has_exif"] = True
                    parse_tiff(tiff, "HEIF Exif item")
        except Exception as exc:
            add("HEIF", "IlocParseNote", "Could not fully parse iloc: " + str(exc))
    if not exif_item_ids:
        idx = data.find(b"Exif\x00\x00")
        if idx >= 0:
            add("HEIF", "ExifSignatureOffset", str(idx))
            ST["has_exif"] = True
            parse_tiff(data[idx + 6:idx + 6 + 262144], "HEIF embedded EXIF signature scan")

def parse_mp4(data):
    boxes = parse_boxes(data, 0, len(data))
    ST["boxes"] = boxes
    parse_ftyp(data, boxes, "Video")
    add("Video", "BoxTree", " -> ".join("%s (%d bytes)" % (path, end - start + 8) for path, btype, start, end in boxes[:80]))
    track_index = 0
    for path, btype, start, end in boxes:
        body = data[start:end]
        if btype == "mvhd" and len(body) >= 20:
            version = body[0]
            if version == 1 and len(body) >= 32:
                created, modified = struct.unpack_from(">QQ", body, 4)
                timescale = struct.unpack_from(">I", body, 20)[0]
                duration = struct.unpack_from(">Q", body, 24)[0]
            else:
                created, modified = struct.unpack_from(">II", body, 4)
                timescale = struct.unpack_from(">I", body, 12)[0]
                duration = struct.unpack_from(">I", body, 16)[0]
            add("Video", "CreationTime", mac_epoch_text(created))
            add("Video", "ModificationTime", mac_epoch_text(modified))
            add("Video", "Timescale", str(timescale))
            if timescale:
                add("Video", "Duration", "%.3f s" % (duration / timescale))
                ST["duration"] = duration / timescale
        elif btype == "tkhd" and len(body) >= 8:
            version = body[0]
            track_index += 1
            try:
                if version == 1:
                    created, modified = struct.unpack_from(">QQ", body, 4)
                    track_id = struct.unpack_from(">I", body, 20)[0]
                    duration = struct.unpack_from(">Q", body, 28)[0]
                else:
                    created, modified = struct.unpack_from(">II", body, 4)
                    track_id = struct.unpack_from(">I", body, 12)[0]
                    duration = struct.unpack_from(">I", body, 20)[0]
                add("Video", "Track%dID" % track_index, str(track_id))
                add("Video", "Track%dCreationTime" % track_index, mac_epoch_text(created))
                if len(body) >= 8:
                    width_fixed, height_fixed = struct.unpack_from(">II", body, len(body) - 8)
                    width = width_fixed >> 16
                    height = height_fixed >> 16
                    if width and height:
                        add("Video", "Track%dDimensions" % track_index, "%dx%d" % (width, height))
                        if "width" not in ST:
                            ST["width"] = width
                            ST["height"] = height
                            add("File", "ImageWidth", str(width))
                            add("File", "ImageHeight", str(height))
            except Exception:
                pass
        elif btype == "mdhd" and len(body) >= 20:
            version = body[0]
            if version == 1 and len(body) >= 32:
                timescale = struct.unpack_from(">I", body, 20)[0]
                duration = struct.unpack_from(">Q", body, 24)[0]
                lang = struct.unpack_from(">H", body, 32)[0] if len(body) >= 34 else 0
            else:
                timescale = struct.unpack_from(">I", body, 12)[0]
                duration = struct.unpack_from(">I", body, 16)[0]
                lang = struct.unpack_from(">H", body, 20)[0] if len(body) >= 22 else 0
            if timescale:
                add("Video", "MediaDuration", "%.3f s (timescale %d)" % (duration / timescale, timescale))
            if lang:
                letters = "".join(chr(((lang >> shift) & 31) + 0x60) for shift in (10, 5, 0))
                add("Video", "MediaLanguage", letters)
        elif btype == "hdlr" and len(body) >= 12:
            add("Video", "HandlerType", decode_text(body[8:12]))
            name = decode_text(body[24:]) if len(body) > 24 else ""
            if name:
                add("Video", "HandlerName", name)
        elif btype in ("©xyz", "\xa9xyz"):
            text = decode_text(body)
            add("GPS", "VideoGPS", text)
            ST["video_gps"] = text
        elif btype in ("©too", "\xa9too"):
            add("Video", "Encoder", decode_text(body))
            ST["encoder"] = decode_text(body)
        elif btype in ("©nam", "\xa9nam"):
            add("Video", "Title", decode_text(body))
        elif btype in ("©day", "\xa9day"):
            add("Video", "CreationDateTag", decode_text(body))
        elif btype in ("©cmt", "\xa9cmt", "©des", "\xa9des"):
            add("Video", "Comment", decode_text(body))
        elif btype == "data" and len(body) > 8:
            text = decode_text(body[8:])
            if text and all(32 <= ord(c) < 127 for c in text):
                if re.search(r"location|ISO6709", path, re.I) or re.match(r"[+-]\d+\.\d+[+-]\d+\.\d+", text):
                    add("GPS", "VideoGPS", text)
                    ST["video_gps"] = text
    if "video_gps" not in ST:
        m = re.search(rb"([+-]\d{1,3}\.\d{3,}[+-]\d{1,3}\.\d{3,}(?:[+-]\d+(?:\.\d+)?)?/)", data)
        if m:
            text = m.group(1).decode("ascii")
            add("GPS", "VideoGPS", text)
            ST["video_gps"] = text
    gps_text = ST.get("video_gps", "")
    m = re.match(r"\s*([+-]\d+(?:\.\d+)?)([+-]\d+(?:\.\d+)?)([+-]\d+(?:\.\d+)?)?", str(gps_text))
    if m:
        lat = float(m.group(1))
        lon = float(m.group(2))
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            ST["gps_lat"] = lat
            ST["gps_lon"] = lon
            add("GPS", "GPSPosition", "%.6f, %.6f" % (lat, lon))
            add("GPS", "GoogleMaps", "https://www.google.com/maps?q=%.6f,%.6f" % (lat, lon))
            add("GPS", "OpenStreetMap", "https://www.openstreetmap.org/?mlat=%.6f&mlon=%.6f&zoom=16" % (lat, lon))
            if m.group(3):
                add("GPS", "GPSAltitudeMeters", m.group(3).lstrip("+") + " m")
    for marker in (b"\xa9xyz",):
        idx = data.find(marker)
        if idx >= 4 and "video_gps" not in ST:
            size = struct.unpack_from(">I", data, idx - 4)[0]
            if 8 < size < 512:
                text = decode_text(data[idx + 4:idx - 4 + size])
                if text:
                    add("GPS", "VideoGPS", text)
                    ST["video_gps"] = text
            break

def detect_type(data, filename=""):
    ext = os.path.splitext(filename)[1].lower().lstrip(".")
    if data[:3] == b"\xff\xd8\xff":
        return "JPEG", "jpg", "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "PNG", "png", "image/png"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "GIF", "gif", "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "WebP", "webp", "image/webp"
    if data[:2] == b"BM":
        return "BMP", "bmp", "image/bmp"
    if data[:4] in (b"II*\x00", b"MM\x00*"):
        return "TIFF", "tif", "image/tiff"
    if data[:4] == b"II+\x00" or data[:4] == b"MM\x00+":
        return "BigTIFF", "tif", "image/tiff"
    if len(data) >= 12 and data[4:8] == b"ftyp":
        ftyp_size = struct.unpack_from(">I", data, 0)[0]
        brand_end = min(ftyp_size, len(data)) if 16 <= ftyp_size <= 256 else min(64, len(data))
        brands = [decode_text(data[i:i + 4]) for i in range(8, brand_end - 3, 4)]
        if any(b in brands for b in ("avif", "avis")):
            return "AVIF", "avif", "image/avif"
        if any(b in brands for b in ("heic", "heix", "heim", "heis", "mif1", "mif2", "msf1", "hevc", "hevx", "avic")):
            return "HEIC/HEIF", "heic", "image/heic"
        return "MP4/MOV", "mp4", "video/mp4"
    if data[:4] == b"%PDF":
        return "PDF", "pdf", "application/pdf"
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "WAV", "wav", "audio/wav"
    if data[:3] == b"ID3" or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return "MP3", "mp3", "audio/mpeg"
    if ext in ("heic", "heif", "avif"):
        return "HEIC/HEIF", ext, "image/heic"
    if ext in ("mp4", "mov", "m4v", "3gp"):
        return "MP4/MOV", ext, "video/mp4"
    return "Unknown", ext or "bin", "application/octet-stream"

def group_value(group, key):
    value = G.get(group, {}).get(key)
    if isinstance(value, list):
        return value[0] if value else None
    return value

def build_composite():
    width = ST.get("width") or RAW.get("ExifImageWidth") or RAW.get("ImageWidth")
    height = ST.get("height") or RAW.get("ExifImageHeight") or RAW.get("ImageHeight")
    if isinstance(width, list):
        width = width[0] if width else None
    if isinstance(height, list):
        height = height[0] if height else None
    if width and height:
        ST["width"] = int(width)
        ST["height"] = int(height)
        add("Composite", "ImageSize", "%dx%d" % (int(width), int(height)))
        add("Composite", "Megapixels", trim_num(round(int(width) * int(height) / 1000000, 2)))
        divisor = math.gcd(int(width), int(height))
        add("Composite", "AspectRatio", "%d:%d (%.3f)" % (int(width) // divisor, int(height) // divisor, int(width) / int(height)))
        orientation = RAW.get("Orientation")
        if orientation in (5, 6, 7, 8):
            add("Composite", "DisplayedSizeAfterOrientation", "%dx%d" % (int(height), int(width)))
    make = RAW.get("Make")
    model = RAW.get("Model")
    if make or model:
        add("Composite", "Camera", " ".join(str(x) for x in (make, model) if x))
    lens = RAW.get("LensModel") or "; ".join(ST.get("xmp_fields", {}).get("aux:Lens", []))
    if lens:
        add("Composite", "Lens", str(lens))
    exposure_parts = []
    if RAW.get("ExposureTime") is not None:
        exposure_parts.append(fmt_exposure(RAW["ExposureTime"]))
    if RAW.get("FNumber") is not None:
        exposure_parts.append(fmt_value("FNumber", RAW["FNumber"]))
    if RAW.get("ISO") is not None:
        exposure_parts.append("ISO " + fmt_value("ISO", RAW["ISO"]))
    if RAW.get("FocalLength") is not None:
        exposure_parts.append(fmt_value("FocalLength", RAW["FocalLength"]))
    if exposure_parts:
        add("Composite", "ExposureSummary", " · ".join(exposure_parts))
    focal35 = rat_float(RAW.get("FocalLengthIn35mmFormat"))
    if focal35:
        hfov = 2 * math.degrees(math.atan(18 / focal35))
        vfov = 2 * math.degrees(math.atan(12 / focal35))
        dfov = 2 * math.degrees(math.atan(21.633 / focal35))
        add("Composite", "FieldOfView35mmEquiv", "H %.1f deg, V %.1f deg, D %.1f deg" % (hfov, vfov, dfov))
    focal = rat_float(RAW.get("FocalLength"))
    fnumber = rat_float(RAW.get("FNumber"))
    exposure_time = rat_float(RAW.get("ExposureTime"))
    if focal and fnumber:
        hyperfocal_m = (focal * focal / (fnumber * 0.029) + focal) / 1000
        add("Composite", "HyperfocalDistanceApprox", trim_num(round(hyperfocal_m, 2)) + " m (full-frame CoC 0.029 mm assumption)")
    if fnumber and exposure_time:
        ev = math.log2((fnumber * fnumber) / exposure_time)
        add("Composite", "LightValueEV100", trim_num(round(ev, 2)))
    if ST.get("gps_lat") is not None:
        add("Composite", "GPSPosition", "%.6f, %.6f" % (ST["gps_lat"], ST["gps_lon"]))
    software_values = []
    for value in (RAW.get("Software"), RAW.get("ImageEditingSoftware"), RAW.get("RAWDevelopingSoftware"), RAW.get("MetadataEditingSoftware"), ST.get("encoder")):
        if value:
            software_values.append(str(value))
    xmp_fields = ST.get("xmp_fields", {})
    for key in ("xmp:CreatorTool", "tiff:Software", "pdf:Producer"):
        software_values.extend(xmp_fields.get(key, []))
    png_text = ST.get("png_text", {})
    for key in ("Software", "Creator", "Producer"):
        if png_text.get(key):
            software_values.append(png_text[key])
    software_text = " | ".join(dict.fromkeys(software_values))
    if software_text:
        add("Composite", "SoftwareTrail", software_text)
    editors = [("photoshop", "Adobe Photoshop"), ("lightroom", "Adobe Lightroom"), ("camera raw", "Adobe Camera Raw"), ("gimp", "GIMP"), ("snapseed", "Snapseed"), ("picsart", "PicsArt"), ("facetune", "Facetune"), ("vsco", "VSCO"), ("instagram", "Instagram"), ("canva", "Canva"), ("affinity", "Affinity Photo"), ("capture one", "Capture One"), ("darktable", "darktable"), ("rawtherapee", "RawTherapee"), ("paint.net", "Paint.NET"), ("pixelmator", "Pixelmator"), ("skylum", "Skylum/Luminar"), ("luminar", "Luminar"), ("topaz", "Topaz"), ("dxo", "DxO"), ("acdsee", "ACDSee"), ("irfanview", "IrfanView"), ("xnview", "XnView"), ("imagemagick", "ImageMagick"), ("ffmpeg", "FFmpeg"), ("handbrake", "HandBrake"), ("whatsapp", "WhatsApp"), ("telegram", "Telegram")]
    hints = []
    edit_score = 0
    lowered = software_text.lower()
    for needle, label in editors:
        if needle in lowered:
            hints.append("Software trail mentions " + label + ": " + software_text)
            edit_score += 35
            break
    history = ST.get("xmp_history", [])
    if history:
        actions = ", ".join(str(e.get("action", "event")) for e in history)
        hints.append("XMP edit history present (%d event(s): %s)" % (len(history), actions))
        edit_score += 30
    if xmp_fields.get("xmpMM:DerivedFrom") or xmp_fields.get("xmpMM:OriginalDocumentID"):
        hints.append("XMP derived-from / original-document identifiers present")
        edit_score += 15
    modify = str(RAW.get("ModifyDate", ""))
    original = str(RAW.get("DateTimeOriginal", ""))
    if modify and original and re.sub(r"\D", "", modify) != re.sub(r"\D", "", original):
        hints.append("ModifyDate (%s) differs from DateTimeOriginal (%s)" % (modify, original))
        edit_score += 20
    xmp_create = "; ".join(xmp_fields.get("xmp:CreateDate", []))
    xmp_modify = "; ".join(xmp_fields.get("xmp:ModifyDate", []))
    if xmp_create and xmp_modify and xmp_create != xmp_modify:
        hints.append("XMP ModifyDate (%s) differs from CreateDate (%s)" % (xmp_modify, xmp_create))
        edit_score += 15
    if group_value("IPTC", "PhotoshopIRBResources"):
        hints.append("Photoshop IRB resources embedded (APP13)")
        edit_score += 15
    if ST.get("thumb_width") and ST.get("width") and ST.get("height"):
        thumb_aspect = ST["thumb_width"] / ST["thumb_height"]
        main_aspect = ST["width"] / ST["height"]
        if abs(thumb_aspect - main_aspect) / main_aspect > 0.02:
            hints.append("Thumbnail aspect %.3f differs from main image aspect %.3f; thumbnail may predate a crop/resize" % (thumb_aspect, main_aspect))
            edit_score += 25
        if ST["thumb_width"] > ST["width"] or ST["thumb_height"] > ST["height"]:
            hints.append("Embedded thumbnail is larger than the main image dimensions")
            edit_score += 15
    exif_w = RAW.get("ExifImageWidth")
    exif_h = RAW.get("ExifImageHeight")
    if exif_w and exif_h and ST.get("width") and (int(exif_w) != int(ST["width"]) or int(exif_h) != int(ST["height"])):
        hints.append("EXIF pixel dimensions %sx%s differ from encoded dimensions %sx%s" % (exif_w, exif_h, ST["width"], ST["height"]))
        edit_score += 15
    if ST.get("progressive"):
        hints.append("Progressive JPEG encoding; common in web/export pipelines, weak edit signal on its own")
        edit_score += 5
    if ST.get("quant_guess"):
        hints.append("Quantization fingerprint: " + ST["quant_guess"])
    if ST.get("trailing_bytes"):
        hints.append("Trailing data after end-of-image marker (%d bytes); possible appended payload" % ST["trailing_bytes"])
        edit_score += 20
    if not ST.get("has_exif") and (xmp_fields or G.get("IPTC")):
        hints.append("No EXIF block, but XMP/IPTC metadata is present; often a re-export or metadata rewrite")
        edit_score += 10
    if png_text.get("Software"):
        hints.append("PNG Software text chunk: " + png_text["Software"])
        edit_score += 20
    if not hints:
        hints.append("No obvious edit signs found in metadata; this does not prove the image is unedited or original")
    verdict = "Likely edited / re-exported" if edit_score >= 40 else ("Possibly edited / re-exported" if edit_score >= 15 else "No obvious edit signs in metadata")
    add("Composite", "EditDetectionVerdict", verdict + " (score %d)" % edit_score)
    add("Composite", "EditHints", hints)
    findings = []
    risk = 0
    def finding(points, text):
        nonlocal risk
        risk += points
        findings.append(text)
    if ST.get("gps_lat") is not None:
        finding(35, "Exact GPS coordinates embedded: %.6f, %.6f" % (ST["gps_lat"], ST["gps_lon"]))
    for key, label in (("BodySerialNumber", "Camera body serial number"), ("LensSerialNumber", "Lens serial number"), ("CameraSerialNumber", "Camera serial number")):
        if RAW.get(key):
            finding(15, label + " embedded: " + str(RAW[key]))
    if xmp_fields.get("aux:SerialNumber") or xmp_fields.get("aux:LensSerialNumber"):
        finding(12, "Serial number present in XMP aux fields")
    for key, label in (("Artist", "Artist name"), ("CameraOwnerName", "Camera owner name"), ("Photographer", "Photographer name"), ("Copyright", "Copyright notice"), ("ImageUniqueID", "Unique image ID")):
        if RAW.get(key):
            finding(10 if key != "Copyright" else 3, label + " embedded: " + str(RAW[key]))
    if xmp_fields.get("dc:creator"):
        finding(10, "XMP creator embedded: " + "; ".join(xmp_fields["dc:creator"]))
    if history or xmp_fields.get("xmpMM:DocumentID"):
        finding(8, "XMP document/history identifiers can link edits and copies")
    byline = group_value("IPTC", "Byline")
    if byline:
        finding(10, "IPTC byline embedded: " + str(byline))
    iptc_place = [str(group_value("IPTC", k)) for k in ("City", "SubLocation", "ProvinceState", "CountryName") if group_value("IPTC", k)]
    if iptc_place:
        finding(8, "IPTC location embedded: " + ", ".join(iptc_place))
    if group_value("IPTC", "CaptionAbstract"):
        finding(5, "IPTC caption embedded")
    if ST.get("thumb_bytes"):
        finding(5, "Embedded thumbnail present; it can retain an older crop or pre-edit image")
    if ST.get("makernote"):
        finding(5, "MakerNotes present (%s); may contain serials, shutter count or device settings" % human_size(len(ST["makernote"])))
    if RAW.get("DateTimeOriginal") or RAW.get("CreateDate"):
        finding(3, "Precise capture timestamp embedded")
    if make or model:
        finding(3, "Camera make/model embedded")
    if software_text:
        finding(2, "Software trail embedded: " + software_text)
    risk = min(risk, 100)
    level = "Critical" if risk >= 70 else ("High" if risk >= 45 else ("Medium" if risk >= 20 else "Low"))
    add("Composite", "PrivacyRiskScore", "%d/100" % risk)
    add("Composite", "PrivacyScore", "%d/100" % (100 - risk))
    add("Composite", "PrivacyLevel", level)
    add("Composite", "PrivacyFindings", findings if findings else ["No major privacy-leaking metadata found"])
    advice = ["Strip all metadata before sharing: exiftool -all= -overwrite_original <file>", "Verify afterwards: exiftool -a -G -s <file> and check EXIF, GPS, XMP, IPTC, MakerNotes, ICC and thumbnail groups are gone", "Re-encode/resize a copy for public sharing; metadata strippers can miss thumbnails, XMP history and appended trailing data", "For video: ffmpeg -i in.mp4 -map_metadata -1 -c copy out.mp4, then verify location and encoder tags are removed", "Check the picture content itself for signs, plates, reflections and landmarks; metadata removal does not hide visual location clues"]
    add("Composite", "StripAdvice", advice)
    ST["privacy_risk"] = risk
    ST["privacy_level"] = level
    ST["edit_verdict"] = verdict

def print_groups():
    order = ["File", "JPEG", "PNG", "WebP", "GIF", "BMP", "HEIF", "Video", "EXIF", "GPS", "XMP", "IPTC", "MakerNotes", "ICC", "Thumbnail", "ReverseSearch", "Composite"]
    keys = [k for k in order if G.get(k)] + [k for k in G if k not in order and G.get(k)]
    for group in keys:
        rows = []
        for key, value in G[group].items():
            values = value if isinstance(value, list) else [value]
            for item in values:
                text = str(item)
                if len(text) > 220:
                    text = text[:217] + "..."
                rows.append([key, text])
        print()
        print("  " + col("[" + group + "]", "cyan"))
        table(["Tag", "Value"], rows)

def image(path_or_url):
    G.clear()
    RAW.clear()
    ST.clear()
    source = str(path_or_url).strip()
    is_url = bool(re.match(r"https?://", source, re.I))
    section("Image EXIF OSINT — " + source)
    data = b""
    local_path = None
    filename = ""
    if is_url:
        quoted = urllib.parse.quote(source, safe="")
        add("ReverseSearch", "GoogleLens", "https://lens.google.com/uploadbyurl?url=" + quoted)
        add("ReverseSearch", "YandexImages", "https://yandex.com/images/search?rpt=imageview&url=" + quoted)
        add("ReverseSearch", "TinEye", "https://tineye.com/search?url=" + quoted)
        add("ReverseSearch", "BingVisualSearch", "https://www.bing.com/images/searchbyimage/upload?imgurl=" + quoted + "&cbir=sbi")
        info("Downloading image bytes for local metadata analysis")
        try:
            status, body, headers, final_url = fetch(source, timeout=15, raw=True, limit=25000000)
        except TypeError:
            status, body, headers, final_url = fetch(source, raw=True)
        if isinstance(body, str):
            body = body.encode("utf-8", "ignore")
        data = body or b""
        filename = urllib.parse.unquote(urllib.parse.urlparse(final_url or source).path.rsplit("/", 1)[-1]) or "remote-image"
        add("File", "SourceURL", source)
        if final_url and final_url != source:
            add("File", "FinalURL", final_url)
        add("File", "HTTPStatus", str(status))
        header_map = {str(k).lower(): v for k, v in (headers or {}).items()}
        if header_map.get("content-type"):
            add("File", "HTTPContentType", header_map["content-type"])
        if header_map.get("content-length"):
            add("File", "HTTPContentLength", header_map["content-length"])
        if header_map.get("last-modified"):
            add("File", "HTTPLastModified", header_map["last-modified"])
        if header_map.get("etag"):
            add("File", "HTTPETag", header_map["etag"])
        if not data:
            bad("Download returned no bytes (HTTP %s)" % status)
            add("File", "Error", "Download returned no bytes (HTTP %s)" % status)
            print_groups()
            return {k: dict(v) for k, v in G.items()}
        if status and status >= 400:
            warn("HTTP %s returned; analyzing response bytes anyway" % status)
    else:
        local_path = os.path.expanduser(source)
        filename = os.path.basename(local_path)
        try:
            with open(local_path, "rb") as handle:
                data = handle.read()
            stat = os.stat(local_path)
        except Exception as exc:
            bad("Cannot read file: " + str(exc))
            add("File", "FileName", filename)
            add("File", "Error", str(exc))
            print_groups()
            return {k: dict(v) for k, v in G.items()}
        add("File", "Directory", os.path.dirname(os.path.abspath(local_path)))
        add("File", "FileModifyDate", datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"))
        add("File", "FileAccessDate", datetime.fromtimestamp(stat.st_atime).strftime("%Y-%m-%d %H:%M:%S"))
        add("File", "FilePermissions", oct(stat.st_mode & 0o777))
        add("ReverseSearch", "GoogleLensUpload", "https://lens.google.com/upload")
        add("ReverseSearch", "YandexImagesUpload", "https://yandex.com/images/")
        add("ReverseSearch", "TinEyeUpload", "https://tineye.com/")
        add("ReverseSearch", "BingVisualSearchUpload", "https://www.bing.com/images/searchbyimage")
        add("ReverseSearch", "Note", "Local file: upload it manually to a reverse-image service; no file was sent anywhere by this module")
    file_type, extension, mime = detect_type(data, filename)
    ST["file_type"] = file_type
    add("File", "FileName", filename)
    add("File", "FileSize", human_size(len(data)))
    add("File", "FileType", file_type)
    add("File", "FileTypeExtension", extension)
    add("File", "MIMEType", mime)
    add("File", "MagicBytes", data[:16].hex(" "))
    add("File", "MD5", hashlib.md5(data).hexdigest())
    add("File", "SHA1", hashlib.sha1(data).hexdigest())
    add("File", "SHA256", hashlib.sha256(data).hexdigest())
    try:
        if file_type == "JPEG":
            parse_jpeg(data)
        elif file_type == "PNG":
            parse_png(data)
        elif file_type == "WebP":
            parse_webp(data)
        elif file_type == "GIF":
            parse_gif(data)
        elif file_type == "BMP":
            parse_bmp(data)
        elif file_type in ("TIFF", "BigTIFF"):
            ST["has_exif"] = True
            parse_tiff(data, "TIFF file")
            if RAW.get("ImageWidth"):
                ST["width"] = RAW["ImageWidth"] if isinstance(RAW["ImageWidth"], int) else ST.get("width")
            if RAW.get("ImageHeight"):
                ST["height"] = RAW["ImageHeight"] if isinstance(RAW["ImageHeight"], int) else ST.get("height")
        elif file_type in ("HEIC/HEIF", "AVIF"):
            parse_heic(data)
        elif file_type == "MP4/MOV":
            parse_mp4(data)
        else:
            warn("Unsupported or unknown container; reporting file identity, hashes and printable strings only")
            strings = printable_strings(data, 6, 30)
            if strings:
                add("File", "PrintableStrings", " | ".join(strings))
    except Exception as exc:
        add("File", "ParseWarning", "Parser stopped early: " + str(exc))
        warn("Parser stopped early: " + str(exc))
    for blob_name, blob in ST.get("embedded_blobs", []):
        try:
            if blob_name == "IPTC-NAA":
                parse_iptc(blob)
            elif blob_name in ("PhotoshopSettings", "PhotoshopEXIF"):
                if b"8BIM" in blob:
                    parse_photoshop_irb(blob)
                elif blob[:2] in (b"II", b"MM"):
                    parse_tiff(blob, blob_name)
                elif b"\x1c\x02" in blob:
                    parse_iptc(blob)
            elif blob_name == "ApplicationNotes":
                if b"<x:xmpmeta" in blob or b"<rdf:RDF" in blob:
                    parse_xmp(blob)
                elif b"8BIM" in blob:
                    parse_photoshop_irb(blob)
                elif b"\x1c\x02" in blob:
                    parse_iptc(blob)
        except Exception:
            pass
    if ST.get("icc_from_exif") and not G.get("ICC"):
        parse_icc(ST["icc_from_exif"])
    if ST.get("icc_from_ps") and not G.get("ICC"):
        parse_icc(ST["icc_from_ps"])
    if ST.get("makernote"):
        parse_makernote(ST["makernote"])
    finalize_gps()
    extract_thumbnail(local_path)
    build_composite()
    dims = "%sx%s" % (ST.get("width"), ST.get("height")) if ST.get("width") and ST.get("height") else "unknown"
    panel("ArgusVeil EXIF Summary", [["File", filename], ["Type", file_type + " · " + mime], ["Size", human_size(len(data))], ["Dimensions", dims], ["GPS", ("%.6f, %.6f" % (ST["gps_lat"], ST["gps_lon"])) if ST.get("gps_lat") is not None else "none found"], ["Edit verdict", ST.get("edit_verdict", "unknown")], ["Privacy", "%s risk %d/100" % (ST.get("privacy_level", "Low"), ST.get("privacy_risk", 0))]])
    if ST.get("gps_lat") is not None:
        lat = ST["gps_lat"]
        lon = ST["gps_lon"]
        rows = [["Latitude (decimal)", "%.6f" % lat], ["Longitude (decimal)", "%.6f" % lon], ["Latitude (DMS)", decimal_to_dms(lat, "N", "S")], ["Longitude (DMS)", decimal_to_dms(lon, "E", "W")]]
        if ST.get("gps_alt") is not None:
            rows.append(["Altitude", trim_num(round(ST["gps_alt"], 2)) + " m"])
        rows.append(["Google Maps", "https://www.google.com/maps?q=%.6f,%.6f" % (lat, lon)])
        rows.append(["OpenStreetMap", "https://www.openstreetmap.org/?mlat=%.6f&mlon=%.6f&zoom=16" % (lat, lon)])
        panel("GPS Location — where this image was taken", rows)
        warn("Exact location is embedded in this image. Strip metadata before sharing it publicly.")
    print_groups()
    findings = G.get("Composite", {}).get("PrivacyFindings", [])
    if isinstance(findings, list) and findings and not findings[0].startswith("No major"):
        print()
        warn("Privacy findings:")
        for item in findings:
            print("    " + col("▸", "yellow") + " " + str(item))
    else:
        print()
        ok("No major privacy-leaking metadata found")
    if ST.get("thumb_path"):
        ok("Thumbnail extracted to " + ST["thumb_path"])
    info("Strip advice is in the [Composite] group; this module never modifies the original file")
    return {k: {kk: (list(vv) if isinstance(vv, list) else vv) for kk, vv in v.items()} for k, v in G.items()}
