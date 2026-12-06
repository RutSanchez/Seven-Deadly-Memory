$ErrorActionPreference = "Stop"
if (Test-Path .env) {
    Write-Host "Ya existe .env. No se modifico para proteger tus claves." -ForegroundColor Yellow
    exit 0
}
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$secretBytes = New-Object byte[] 64
$rng.GetBytes($secretBytes)
$djangoSecret = [BitConverter]::ToString($secretBytes).Replace("-", "")
$dbBytes = New-Object byte[] 32
$rng.GetBytes($dbBytes)
$dbPassword = [BitConverter]::ToString($dbBytes).Replace("-", "")
$rng.Dispose()
$content = @"
DOMINIO=localhost
DJANGO_SECRET_KEY=$djangoSecret
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=https://localhost
POSTGRES_DB=seven_memory
POSTGRES_USER=seven_memory
POSTGRES_PASSWORD=$dbPassword
POSTGRES_HOST=db
POSTGRES_PORT=5432
"@
Set-Content -Path .env -Value $content -Encoding ASCII
Write-Host "Archivo .env creado con claves aleatorias." -ForegroundColor Green
