---
name: free-up-disk-space
description: Find what is taking up the room on the person's drive or disk, say it in plain words, and free room safely - measure first without changing anything, delete only temporary files and what programs download again, only after a yes that names each place and its size. Use when the person asks why their drive, SSD or storage is full, what takes the space, or to clean up, free up room or delete temporary files.
---

# Freeing room on a drive

The person may not be able to read code and may use a screen reader. You measure, you say what you found in short plain sentences, and nothing is deleted before they said yes to it.

If you have a tool that says what takes the room on their drive (VisionClaw gives you one named what_takes_space), use that instead of the script below.

## 1. Measure first, changing nothing

On Windows run this as it is, in PowerShell. It only reads. It takes a few minutes on a full drive; say so before you start it, and give the command time. Windows' own folder is left out: nothing there is to be deleted by hand.

```powershell
Add-Type @'
using System.IO;
public static class Room {
  public static long Size(string path) {
    long total = 0;
    var stack = new System.Collections.Generic.Stack<DirectoryInfo>();
    stack.Push(new DirectoryInfo(@"\\?\" + path));
    while (stack.Count > 0) {
      var folder = stack.Pop();
      try {
        foreach (var item in folder.EnumerateFileSystemInfos()) {
          int a = (int)item.Attributes;
          var sub = item as DirectoryInfo;
          if (sub != null) { if ((a & 0x400) == 0 || folder.FullName.Contains("OneDrive")) stack.Push(sub); }
          else if ((a & 0x401000) == 0) total += ((FileInfo)item).Length;
        }
      } catch (System.Exception) { }
    }
    return total;
  }
}
'@
function Size($p) { [Room]::Size($p) }
$d = Get-PSDrive -Name $env:SystemDrive.TrimEnd(':')
"Drive $($d.Name): $([math]::Round($d.Free/1GB)) GB free of $([math]::Round(($d.Free+$d.Used)/1GB)) GB"
$where = $env:USERPROFILE, "$env:USERPROFILE\OneDrive", $env:LOCALAPPDATA, $env:APPDATA, $env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:ProgramData
$all = foreach ($w in $where) { Get-ChildItem -LiteralPath $w -Directory -Force -ErrorAction SilentlyContinue |
  Where-Object { -not ($_.Attributes -band 1024) -or $_.Name -like 'OneDrive*' } |
  Where-Object { $_.FullName -notin $env:LOCALAPPDATA, $env:APPDATA, "$env:USERPROFILE\AppData", "$env:USERPROFILE\OneDrive" } |
  ForEach-Object { [pscustomobject]@{ GB = [math]::Round((Size $_.FullName) / 1GB, 1); Folder = $_.FullName } } }
$all | Sort-Object GB -Descending | Select-Object -First 12 | ForEach-Object { "$($_.GB) GB  $($_.Folder)" }
$old = (Get-Date).AddDays(-2)
$temp = Get-ChildItem -LiteralPath "$env:LOCALAPPDATA\Temp" -Force -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -lt $old -and $_.CreationTime -lt $old }
$sum = 0; foreach ($t in $temp) { if ($t.PSIsContainer) { $sum += Size $t.FullName } else { $sum += $t.Length } }
"Temporary files older than 2 days: $([math]::Round($sum/1GB, 2)) GB"
foreach ($c in "$env:LOCALAPPDATA\pip\cache", "$env:LOCALAPPDATA\npm-cache", "$env:LOCALAPPDATA\CrashDumps") {
  if (Test-Path -LiteralPath $c) { "$([math]::Round((Size $c)/1GB, 2)) GB  $c" } }
```

On macOS or Linux, measure with `df -h` and `du -xhd1 ~ 2>/dev/null | sort -h | tail -15`, and look at `~/.cache`, the system's temporary folder and the package caches.

## 2. Say what you found

Short, in this order: how much is free and whether room is short at all; what is safe to delete, with its size; then the largest things that are theirs to decide about, numbered, each with what can be done: files in OneDrive can be set to Free up space, which keeps them online; programs are uninstalled in Settings, Apps; AI models can be downloaded again.

## 3. Delete only what they said yes to

Ask once, naming each place and its size, and say that it cannot be undone. Only these may be deleted: temporary files older than 2 days, the download caches of pip and npm (`pip cache purge`, `npm cache clean --force`), and crash dumps. The Recycle Bin only when they name it.

Never delete their documents, pictures, music, downloads, projects or anything in OneDrive, never a folder of a program or of Windows, and never anything you did not measure. Do not follow links or junctions. A file that is in use stays; say how many stayed.

For the temporary files on Windows, after the yes:

```powershell
$old = (Get-Date).AddDays(-2)
Get-ChildItem -LiteralPath "$env:LOCALAPPDATA\Temp" -Force | Where-Object { $_.LastWriteTime -lt $old -and $_.CreationTime -lt $old -and -not ($_.Attributes -band 1024) } |
  ForEach-Object { Remove-Item -LiteralPath $_.FullName -Recurse -Force -ErrorAction SilentlyContinue }
```

## 4. Say what happened

Measure the free room again and say how much was freed, what stayed and why.
