package main

import (
	"fmt"

	"github.com/klevinn/Golang-Projects/array"
	"github.com/klevinn/Golang-Projects/golang"
)

func menu() {
	fmt.Println("1. Decimal To Binary / Binary To Decimal")
	fmt.Println("2. Bubble Sort / Reverse Bubble Sort")
	fmt.Println("3. Selection Sort / Reverse Selection Sort")
	fmt.Println("4. Insertion Sort / Reverse Insertion Sort")
	fmt.Println("5. Merge Sort / Reverse Merge Sort")
	fmt.Println("0. Exit")
}

func main() {
	menu()
	for {
		var choice int
		fmt.Print("Which function would you like to see? ")
		_, err := fmt.Scan(&choice)
		if err != nil {
			fmt.Println("Please enter a valid option")
		} else {
			if choice == 1 {
				fmt.Println("1. Decimal To Binary")
				golang.DecimalToBinary()
				fmt.Println("2. Binary To Decimal")
				golang.BinaryToDecimal()
			} else if choice == 2 {
				array.PrintPresetArray()
				fmt.Println("1. Bubble Sort")
				golang.BubbleSort()
				fmt.Println("2. Reverse Bubble Sort")
				golang.RevBubbleSort()
			} else if choice == 3 {
				array.PrintPresetArray()
				fmt.Println("1. Selection Sort")
				golang.SelectionSort()
				fmt.Println("2. Reverse Selection Sort")
				golang.RevSelectionSort()
			} else if choice == 4 {
				array.PrintPresetArray()
				fmt.Println("1. Insertion Sort")
				golang.InsertionSort()
				fmt.Println("2. Reverse Insertion Sort")
				golang.RevInsertionSort()
			} else if choice == 5 {
				array.PrintPresetArray()
				fmt.Println("1. Merge Sort")
				sortedlist := golang.MergeSort(array.TestArr)
				fmt.Println("Sorted Array:", sortedlist)
				fmt.Println("2. Reverse Merge Sort")
				sortedlist2 := golang.RevMergeSort(array.TestArr)
				fmt.Println("Sorted Array:", sortedlist2)
			} else if choice == 0 {
				break
			}
		}
	}
}
