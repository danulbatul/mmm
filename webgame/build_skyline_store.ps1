$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.IO.Compression.FileSystem

$source = Join-Path $PSScriptRoot 'dist/twilight-skyline-pack.zip'
$output = Join-Path $PSScriptRoot 'store'
$scratch = Join-Path $PSScriptRoot ('.skyline-store-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $scratch | Out-Null
$layers = @()
$files = 'sky-sunset.png', 'skyline-far.png', 'skyline-mid.png', 'skyline-front.png', 'utility-lines.png'
$speeds = 0, 0.10, 0.28, 0.52, 0.52

function Draw-Skyline($canvas, [int]$width, [int]$height, [double]$camera, [int]$top = 0) {
    $scale = $height / 540.0
    for ($index = 0; $index -lt $layers.Count; $index++) {
        $layer = $layers[$index]
        $offset = [int][math]::Round($camera * $speeds[$index]) % $layer.Width
        for ($x = -$offset; $x * $scale -lt $width; $x += $layer.Width) {
            $left = [int][math]::Round($x * $scale)
            $right = [int][math]::Round(($x + $layer.Width) * $scale)
            $canvas.DrawImage($layer, [Drawing.Rectangle]::new($left, $top, $right - $left, $height))
        }
    }
}

try {
    [IO.Compression.ZipFile]::ExtractToDirectory($source, $scratch)
    foreach ($file in $files) { $layers += [Drawing.Bitmap]::new((Join-Path $scratch $file)) }
    $cover = [Drawing.Bitmap]::new(630, 500)
    $canvas = [Drawing.Graphics]::FromImage($cover)
    $cream = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(255, 246, 218))
    $muted = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(241, 206, 199))
    $headline = [Drawing.Font]::new('Georgia', 63, [Drawing.FontStyle]::Bold, [Drawing.GraphicsUnit]::Pixel)
    $subtitle = [Drawing.Font]::new('Segoe UI', 21, [Drawing.FontStyle]::Regular, [Drawing.GraphicsUnit]::Pixel)
    $format = [Drawing.StringFormat]::new([Drawing.StringFormat]::GenericTypographic)
    $format.Alignment = [Drawing.StringAlignment]::Center
    try {
        $canvas.Clear($layers[0].GetPixel(0, 0))
        $canvas.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $canvas.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
        Draw-Skyline $canvas 630 396 60 104
        $fadeArea = [Drawing.Rectangle]::new(0, 103, 630, 132)
        $night = $layers[0].GetPixel(0, 0)
        $fade = [Drawing.Drawing2D.LinearGradientBrush]::new($fadeArea, $night, [Drawing.Color]::FromArgb(0, $night), [Drawing.Drawing2D.LinearGradientMode]::Vertical)
        try { $canvas.FillRectangle($fade, $fadeArea) } finally { $fade.Dispose() }
        $canvas.DrawString('Twilight', $headline, $cream, [Drawing.PointF]::new(315, 46), $format)
        $canvas.DrawString('Skyline', $headline, $cream, [Drawing.PointF]::new(315, 111), $format)
        $canvas.DrawString('Sunset city parallax', $subtitle, $muted, [Drawing.PointF]::new(315, 193), $format)
        $cover.Save((Join-Path $output 'twilight-skyline-cover.jpg'), [Drawing.Imaging.ImageFormat]::Jpeg)
    } finally {
        foreach ($object in $format, $subtitle, $headline, $muted, $cream, $canvas, $cover) { $object.Dispose() }
    }

    $sheet = [Drawing.Bitmap]::new(960, 540)
    $canvas = [Drawing.Graphics]::FromImage($sheet)
    $label = [Drawing.Font]::new('Segoe UI', 19, [Drawing.FontStyle]::Bold, [Drawing.GraphicsUnit]::Pixel)
    $ink = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(246, 232, 223))
    $card = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(36, 29, 52))
    $wireCard = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(192, 163, 169))
    $names = 'Fixed sky', 'Far skyline', 'Middle skyline', 'Front skyline', 'Utility lines', 'Assembled scene'
    $composite = [Drawing.Bitmap]::new((Join-Path $scratch 'sample-composite.png'))
    try {
        $canvas.Clear([Drawing.Color]::FromArgb(23, 18, 37))
        $canvas.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
        $canvas.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        for ($index = 0; $index -lt $names.Count; $index++) {
            $x = 24 + ($index % 3) * 310
            $y = 49 + [math]::Floor($index / 3) * 240
            $rect = [Drawing.Rectangle]::new($x, $y + 37, 292, 164)
            $canvas.FillRectangle($(if ($index -eq 4) { $wireCard } else { $card }), $rect)
            $layer = if ($index -lt $layers.Count) { $layers[$index] } else { $composite }
            if ($index -eq 4) {
                $width = [int][math]::Round($layer.Width * $rect.Height / $layer.Height)
                $state = $canvas.Save()
                $canvas.SetClip($rect)
                for ($tile = $rect.Left; $tile -lt $rect.Right; $tile += $width) {
                    $canvas.DrawImage($layer, [Drawing.Rectangle]::new($tile, $rect.Top, $width, $rect.Height))
                }
                $canvas.Restore($state)
            } else {
                $canvas.DrawImage($layer, $rect, [Drawing.Rectangle]::new(0, 0, 960, 540), [Drawing.GraphicsUnit]::Pixel)
            }
            $canvas.DrawString($names[$index], $label, $ink, [Drawing.PointF]::new($x, $y))
        }
        $sheet.Save((Join-Path $output 'twilight-skyline-layers.jpg'), [Drawing.Imaging.ImageFormat]::Jpeg)
    } finally {
        foreach ($object in $composite, $wireCard, $card, $ink, $label, $canvas, $sheet) { $object.Dispose() }
    }

    $frame = [Drawing.Bitmap]::new(640, 360)
    $canvas = [Drawing.Graphics]::FromImage($frame)
    $canvas.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    try {
        $totalFrames = 90
        for ($index = 0; $index -lt $totalFrames; $index++) {
            $camera = 240 * (1 - [math]::Cos(2 * [math]::PI * $index / $totalFrames))
            Draw-Skyline $canvas 640 360 $camera
            $frame.Save((Join-Path $scratch ('frame-{0:000}.png' -f $index)), [Drawing.Imaging.ImageFormat]::Png)
        }
    } finally {
        $canvas.Dispose()
        $frame.Dispose()
    }
    $gif = Join-Path $output 'twilight-skyline-motion.gif'
    ffmpeg -hide_banner -loglevel error -y -framerate 15 -i (Join-Path $scratch 'frame-%03d.png') -filter_complex_threads 2 -filter_complex 'split[a][b];[a]palettegen=max_colors=160[p];[b][p]paletteuse=dither=bayer:bayer_scale=4' -loop 0 $gif
    if ($LASTEXITCODE -ne 0) { throw 'Could not encode the parallax preview' }
} finally {
    foreach ($layer in $layers) { $layer.Dispose() }
    $dir = Get-Item -LiteralPath $scratch
    if ($dir.FullName -ne $scratch -or $dir.Parent.FullName -ne $PSScriptRoot -or ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Unexpected temporary folder; cleanup stopped'
    }
    Remove-Item -LiteralPath $dir.FullName -Recurse -Force
}
