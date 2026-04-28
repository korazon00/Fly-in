

# def searchInsert(nums: list[int]) -> int:

#     m = min(nums)
#     pppppnums = nums[nums.index(max(nums)):]
#     x = max(pppppnums)
#     if nums.index(x) > nums.index(m):
#         # return (1 if nums.index(x) == 1 else nums.index(x) + 1)
#         return nums.index(x) + 1
#     else:
#         return 0

# print(searchInsert([1,4,2]))



def detecteven(n):
    if n%2 == 0:
        print(n, "3adad jawji")
    else:
        print(n, "3adad fardi")
detecteven(15)