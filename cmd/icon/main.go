// Generate the Windows resources consumed by Go and the Wails title bar.
package main

import (
	"encoding/json"
	"os"

	"github.com/tc-hib/winres"
	"github.com/tc-hib/winres/version"
)

func must(err error) {
	if err != nil {
		panic(err)
	}
}

func main() {
	manifest, err := os.ReadFile("ui/package.json")
	must(err)
	var product struct {
		Name    string `json:"productName"`
		Version string `json:"version"`
	}
	must(json.Unmarshal(manifest, &product))

	// Preserve all hand-tuned sizes from the supplied ICO. Wails uses group 3.
	source, err := os.Open("assets/foliosail.ico")
	must(err)
	icon, err := winres.LoadICO(source)
	must(err)
	must(source.Close())
	var rs winres.ResourceSet
	must(rs.SetIcon(winres.ID(3), icon))

	var details version.Info
	must(details.Set(version.LangDefault, version.ProductName, product.Name))
	must(details.Set(version.LangDefault, version.FileDescription, product.Name))
	must(details.Set(version.LangDefault, version.OriginalFilename, product.Name+".exe"))
	details.SetProductVersion(product.Version)
	details.SetFileVersion(product.Version)
	rs.SetVersionInfo(details)

	out, err := os.Create("icon_windows_amd64.syso")
	must(err)
	must(rs.WriteObject(out, winres.ArchAMD64))
	must(out.Close())
}
