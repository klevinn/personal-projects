package golang

import (
	"fmt"

	"github.com/klevinn/Golang-Projects/array"
)

func BubbleSort() {
	n := len(array.PresetArr)
	for i := 0; i < n; i++ {
		for j := 0; j < n-1; j++ {
			if array.PresetArr[j] > array.PresetArr[j+1] {
				store := array.PresetArr[j]
				array.PresetArr[j] = array.PresetArr[j+1]
				array.PresetArr[j+1] = store
			}
		}
	}
	fmt.Println("Sorted Array:", array.PresetArr)
}

func RevBubbleSort() {
	n := len(array.PresetArr)
	for i := 0; i < n; i++ {
		for j := 0; j < n-1; j++ {
			if array.PresetArr[j] < array.PresetArr[j+1] {
				store := array.PresetArr[j]
				array.PresetArr[j] = array.PresetArr[j+1]
				array.PresetArr[j+1] = store
			}
		}
	}
	fmt.Println("Reverse Sorted Array:", array.PresetArr)
}
