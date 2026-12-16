package main

import (
	"image"
	"image/color"
	"math"
	"os"

	"github.com/tc-hib/winres"
)

func must(err error) {
	if err != nil {
		panic(err)
	}
}

func main() {
	pic := image.NewNRGBA(image.Rect(0, 0, 512, 512))
	for i := 0; i < 512; i++ {
		for j := 0; j < 512; j++ {
			x, y := float64(i)/8, float64(j)/8
			if math.Hypot(math.Max(0, math.Abs(x-32)-17), math.Max(0, math.Abs(y-32)-17)) > 13 {
				continue
			}
			c := color.NRGBA{uint8(105 - y*.42), uint8(94 - y*.47), uint8(240 - y*.60), 255}
			u := x + .14*(y-32)
			if u > 19 && u < 28 && y > 15 && y < 49 || u >= 28 && u < 45 && y > 15 && y < 23 {
				c = color.NRGBA{255, 255, 255, 255}
			}
			if u > 30.5 && u < 41.5 && y > 29 && y < 36.5 {
				c = color.NRGBA{173, 247, 221, 255}
			}
			pic.SetNRGBA(i, j, c)
		}
	}
	icon, err := winres.NewIconFromResizedImage(pic, []int{16, 20, 24, 32, 40, 48, 64, 128, 256})
	must(err)
	rs := winres.ResourceSet{}
	must(rs.SetIcon(winres.ID(3), icon))
	f, err := os.Create("icon_windows_amd64.syso")
	must(err)
	must(rs.WriteObject(f, winres.ArchAMD64))
	must(f.Close())
}
