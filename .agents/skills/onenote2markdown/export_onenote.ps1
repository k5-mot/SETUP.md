# main.py がセクションファイルをコピーしたフォルダーをノートブックとして開き、各ページのXMLを書き出す。
# OneNoteのCOMを使うため、Windows PowerShell 5.1で実行する。
param(
    [Parameter(Mandatory)][string]$NotebookDir,
    [Parameter(Mandatory)][string]$PageDir
)
$ErrorActionPreference = "Stop"
$OneNote = New-Object -ComObject OneNote.Application
$Ns = @{ one = 'http://schemas.microsoft.com/office/onenote/2013/onenote' }

# 開いた直後のセクションは読み込みが終わるまでhrNotYetSynchronizedになるため、読み込みを待って再試行する
function Invoke-WhenLoaded([scriptblock]$Action) {
    $Deadline = (Get-Date).AddSeconds(60)
    while ($true) {
        try {
            return & $Action
        } catch {
            $Code = $_.Exception.InnerException.HResult
            if ($Code -ne 0x8004201D -or (Get-Date) -gt $Deadline) { throw }   # hrNotYetSynchronized
            Start-Sleep -Milliseconds 500
        }
    }
}

function Get-Hierarchy([string]$Id, [int]$Scope) {
    Invoke-WhenLoaded {
        $Result = ''
        $OneNote.GetHierarchy($Id, $Scope, [ref]$Result)
        $Result
    }
}

# 1. フォルダーをノートブックとして開く
#    .oneを「開いているセクション」として開くと、COMでは閉じることも一覧から外すこともできないため、ノートブックとして開いて閉じる。
$NotebookId = ''
$OneNote.OpenHierarchy($NotebookDir, '', [ref]$NotebookId, 0)   # cftNone

try {
    $Manifest = @()
    $Number = 0
    # 2. コピーした順（ファイル名の連番）にセクションを読む
    foreach ($File in Get-ChildItem -LiteralPath $NotebookDir -Filter '*.one' | Sort-Object Name) {
        $SectionId = ''
        $OneNote.OpenHierarchy($File.Name, $NotebookId, [ref]$SectionId, 0)   # cftNone
        # 開いた直後のセクションはページを読み込んでいないため、同期を要求してから一覧が現れるまで待つ
        $OneNote.SyncHierarchy($SectionId)
        $Deadline = (Get-Date).AddSeconds(60)
        do {
            $Section = (Select-Xml -Content (Get-Hierarchy $SectionId 4) -XPath '/one:Section' -Namespace $Ns).Node   # hsPages
            if ($Section.areAllPagesAvailable -ne 'false') { break }
            if ((Get-Date) -gt $Deadline) { throw "ページを読み込めない: $($File.Name)" }
            Start-Sleep -Milliseconds 500
        } while ($true)

        # 3. 画像のデータを含めて、ページごとのXMLを書き出す
        foreach ($Page in @(Select-Xml -Content $Section.OuterXml -XPath '//one:Page' -Namespace $Ns | ForEach-Object { $_.Node })) {
            $Number++
            $Content = Invoke-WhenLoaded {
                $Result = ''
                $OneNote.GetPageContent($Page.ID, [ref]$Result, 1)   # piBinaryData
                $Result
            }
            $PageFile = Join-Path $PageDir ('{0:D4}.xml' -f $Number)
            [IO.File]::WriteAllText($PageFile, $Content, (New-Object Text.UTF8Encoding $false))
            $Manifest += [pscustomobject]@{ section = $File.BaseName; title = $Page.name; file = $PageFile }
        }
    }
    $Json = ConvertTo-Json -InputObject @($Manifest) -Depth 3
    [IO.File]::WriteAllText((Join-Path $PageDir 'manifest.json'), $Json, (New-Object Text.UTF8Encoding $false))
}
finally {
    # 4. ノートブックを閉じ、OneNoteの一覧から外す
    $OneNote.CloseNotebook($NotebookId)
}
