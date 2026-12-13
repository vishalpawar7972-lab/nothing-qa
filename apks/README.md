# Prebuilt Android APKs

Place `.apk` files here if you want to commit and test them directly from this repository using `nothing-qa.ps1`:

```powershell
.\nothing-qa.ps1 test-apk -ApkPath "apks/your-app.apk" -AppId "com.example.yourapp"
```

Alternatively, pass `-ApkUrl "https://..."` to download an APK from a URL or GitHub Release without committing binaries to git.
