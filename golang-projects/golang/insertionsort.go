package golang

import (
	"fmt"

	"github.com/klevinn/Golang-Projects/array"
)

func InsertionSort() {
	n := len(array.PresetArr)
	for i := 1; i < n; i++ {
		key := array.PresetArr[i]
		j := i
		for j > 0 && array.PresetArr[j-1] > key {
			array.PresetArr[j] = array.PresetArr[j-1]
			j -= 1
		}
		array.PresetArr[j] = key
	}
	fmt.Println("Sorted Array:", array.PresetArr)
}

func RevInsertionSort() {
	n := len(array.PresetArr)
	for i := 1; i < n; i++ {
		key := array.PresetArr[i]
		j := i
		for j > 0 && array.PresetArr[j-1] < key {
			array.PresetArr[j] = array.PresetArr[j-1]
			j -= 1
		}
		array.PresetArr[j] = key
	}
	fmt.Println("Sorted Array:", array.PresetArr)
}
