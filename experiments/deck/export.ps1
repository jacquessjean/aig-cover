param([string]$Repo, [string]$Out)
$pp = New-Object -ComObject PowerPoint.Application
foreach ($name in @("slides", "presentation")) {
  $p = $pp.Presentations.Open("$Repo\$name.pptx", $true, $false, $false)
  $p.SaveAs("$Out$name.pdf", 32)
  $dir = "$Out\$name"
  New-Item -ItemType Directory -Force $dir | Out-Null
  Get-ChildItem $dir -Filter *.png | Remove-Item -Force
  $i = 1
  foreach ($s in $p.Slides) { $s.Export("$dir\s$('{0:D2}' -f $i).png", "PNG", 1600, 900); $i++ }
  $p.Close()
}
$pp.Quit()
"done"
