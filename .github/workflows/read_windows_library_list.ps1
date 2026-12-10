param(
    [Parameter(Mandatory=$true)][long]$WindowHandle,
    [Parameter(Mandatory=$true)][string]$Fixture,
    [Parameter(Mandatory=$true)][string]$Evidence
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$expect = Get-Content -LiteralPath $Fixture -Raw -Encoding UTF8 | ConvertFrom-Json
$window = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]$WindowHandle)
if ($null -eq $window -or $window.Current.ProcessId -ne $expect.pid) {
    throw 'The settings window does not belong to the installed application under test.'
}

function Find-VisibleControl($property, [string]$value) {
    $condition = [System.Windows.Automation.PropertyCondition]::new($property, $value)
    $elements = $window.FindAll([System.Windows.Automation.TreeScope]::Descendants, $condition)
    foreach ($element in $elements) {
        if (!$element.Current.IsOffscreen -and !$element.Current.BoundingRectangle.IsEmpty) {
            return $element
        }
    }
    return $null
}

function Wait-VisibleControl($property, [string]$value) {
    $clock = [System.Diagnostics.Stopwatch]::StartNew()
    while ($clock.Elapsed.TotalSeconds -lt 12) {
        $visible = Find-VisibleControl $property $value
        if ($null -ne $visible) { return $visible }
        Start-Sleep -Milliseconds 200
    }
    throw "Control is absent from the visible native settings window: $value"
}

function Invoke-Control([string]$id) {
    $button = Wait-VisibleControl ([System.Windows.Automation.AutomationElement]::AutomationIdProperty) $id
    $pattern = $button.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
    $pattern.Invoke()
}

Invoke-Control 'library-list'
$pathProperty = [System.Windows.Automation.AutomationElement]::NameProperty
$idProperty = [System.Windows.Automation.AutomationElement]::AutomationIdProperty
$observed = @()
foreach ($item in $expect.records) {
    $label = Wait-VisibleControl $pathProperty $item.root
    $control = $null
    if ($item.action) {
        $control = (Wait-VisibleControl $idProperty $item.action).Current.AutomationId
    }
    $observed += [ordered]@{ root = $label.Current.Name; instance_id = $item.instance_id; action = $control }
}
Invoke-Control ("switch-" + $expect.switch_to)
Wait-VisibleControl $idProperty 'library-list' | Out-Null
Wait-VisibleControl $pathProperty $expect.destination | Out-Null
$result = [ordered]@{
    native_process = $window.Current.ProcessId
    window_handle = $WindowHandle
    records = $observed
    selected_instance = $expect.switch_to
    active_path_after_click = $expect.destination
}
[System.IO.File]::WriteAllText($Evidence, ($result | ConvertTo-Json -Depth 5), [System.Text.UTF8Encoding]::new($false))
