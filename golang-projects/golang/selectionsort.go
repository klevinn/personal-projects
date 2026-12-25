package golang

import (
	"fmt"

	"github.com/klevinn/Golang-Projects/array"
)

func SelectionSort() {
	n := len(array.PresetArr)
	for i := 0; i < n; i++ {
		lowest := i
		for j := i + 1; j < n; j++ {
			if array.PresetArr[j] < array.PresetArr[lowest] {
				lowest = j
			}
		}

		store := array.PresetArr[i]
		array.PresetArr[i] = array.PresetArr[lowest]
		array.PresetArr[lowest] = store
	}

	fmt.Println("Sorted Array:", array.PresetArr)
}

func RevSelectionSort() {
	n := len(array.PresetArr)
	for i := 0; i < n; i++ {
		lowest := i
		for j := i + 1; j < n; j++ {
			if array.PresetArr[j] > array.PresetArr[lowest] {
				lowest = j
			}
		}

		store := array.PresetArr[i]
		array.PresetArr[i] = array.PresetArr[lowest]
		array.PresetArr[lowest] = store
	}

	fmt.Println("Reverse Sorted Array:", array.PresetArr)
}
