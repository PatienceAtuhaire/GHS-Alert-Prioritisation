# Turn each {wav, text} entry of a JSON file into a spoken .wav using Windows' built-in text-to-speech.
param([string]$JsonPath)
Add-Type -AssemblyName System.Speech
$jobs = Get-Content $JsonPath -Raw -Encoding UTF8 | ConvertFrom-Json
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voice.SelectVoice("Microsoft Zira Desktop")
$voice.Rate = 0
foreach ($job in $jobs) {
    $voice.SetOutputToWaveFile($job.wav)
    $voice.Speak($job.text)
    $voice.SetOutputToNull()
}
$voice.Dispose()
Write-Output ("spoke {0} scenes" -f @($jobs).Count)
