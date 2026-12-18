# Code-only human labels: safety contract types

Label each function **from the signature and body alone**. The original
Rust documentation is deliberately removed. The string contents of the code
are removed in the same way as in the model input.

For each function, mark 1 for each contract type it places on its caller,
and 0 otherwise. A function may have several types. There is no 'none'
column here: every test function has at least one of these seven types in its
documented safety contract, though you should mark what the code supports,
not what you guess the documentation says.

Types (the definitions and mapped safety tags are in `out/label_mapping.json`:

- **ValidPointer**: pointer is non-null/valid/allocated for the operation
- **Aligned**: pointer/layout alignment (including valid Layout/size)
- **InBounds**: pointer/slice bounds or non-overlap
- **NumericRange**: arithmetic/length/index value is in range and does not overflow
- **Initialized**: memory/value is initialized
- **AliasOwnership**: aliasing, lifetime, ownership or allocation-ownership constraints
- **ValidValue**: the value/bit pattern/type/trait is valid (UTF-8, bool, type constraint, reachability, etc.)

Write your answers into `labels_template.csv` using ids T001, T002, ...
Do not open `gold.json` while labelling.

## T001

```rust
unsafe fn alloc (layout : Layout) -> * mut u8 { unsafe { __rust_no_alloc_shim_is_unstable_v2 () ; __rust_alloc (layout . size () , layout . alignment ()) } }
```

## T002

```rust
unsafe fn alloc_zeroed (layout : Layout) -> * mut u8 { unsafe { __rust_no_alloc_shim_is_unstable_v2 () ; __rust_alloc_zeroed (layout . size () , layout . alignment ()) } }
```

## T003

```rust
unsafe fn dealloc (ptr : * mut u8 , layout : Layout) { unsafe { dealloc_nonnull (NonNull :: new_unchecked (ptr) , layout) } }
```

## T004

```rust
unsafe fn realloc (ptr : * mut u8 , layout : Layout , new_size : usize) -> * mut u8 { unsafe { realloc_nonnull (NonNull :: new_unchecked (ptr) , layout , new_size) } }
```

## T005

```rust
unsafe fn assume_init (self) -> Arc < T , A > { let (ptr , alloc) = Arc :: into_inner_with_allocator (self) ; unsafe { Arc :: from_inner_in (ptr . cast () , alloc) } }
```

## T006

```rust
unsafe fn assume_init (self) -> Arc < [T] , A > { let (ptr , alloc) = Arc :: into_inner_with_allocator (self) ; unsafe { Arc :: from_ptr_in (ptr . as_ptr () as _ , alloc) } }
```

## T007

```rust
unsafe fn decrement_strong_count (ptr : * const T) { unsafe { Arc :: decrement_strong_count_in (ptr , Global) } }
```

## T008

```rust
unsafe fn decrement_strong_count_in (ptr : * const T , alloc : A) { unsafe { drop (Arc :: from_raw_in (ptr , alloc)) } ; }
```

## T009

```rust
unsafe fn downcast_unchecked < T > (self) -> Arc < T , A > where T : Any + Send + Sync , { unsafe { let (ptr , alloc) = Arc :: into_inner_with_allocator (self) ; Arc :: from_inner_in (ptr . cast () , alloc) } }
```

## T010

```rust
unsafe fn from_raw (ptr : * const T) -> Self { unsafe { Arc :: from_raw_in (ptr , Global) } }
```

## T011

```rust
unsafe fn from_raw_in (ptr : * const T , alloc : A) -> Self { unsafe { let offset = data_offset (ptr) ; let arc_ptr = ptr . byte_sub (offset) as * mut ArcInner < T > ; Self :: from_ptr_in (arc_ptr , alloc) } }
```

## T012

```rust
unsafe fn get_mut_unchecked (this : & mut Self) -> & mut T { unsafe { & mut (* this . ptr . as_ptr ()) . data } }
```

## T013

```rust
unsafe fn increment_strong_count (ptr : * const T) { unsafe { Arc :: increment_strong_count_in (ptr , Global) } }
```

## T014

```rust
unsafe fn increment_strong_count_in (ptr : * const T , alloc : A) where A : AllocatorClone , { let arc = unsafe { mem :: ManuallyDrop :: new (Arc :: from_raw_in (ptr , alloc)) } ; let _arc_clone : mem :: ManuallyDrop < _ > = arc . clone () ; }
```

## T015

```rust
unsafe fn assume_init (self) -> UniqueArc < T , A > { let (ptr , alloc) = UniqueArc :: into_inner_with_allocator (self) ; unsafe { UniqueArc :: from_inner_in (ptr . cast () , alloc) } }
```

## T016

```rust
unsafe fn from_raw (ptr : * const T) -> Self { let offset = unsafe { data_offset (ptr) } ; let rc_ptr = unsafe { ptr . byte_sub (offset) as * mut ArcInner < T > } ; Self { ptr : unsafe { NonNull :: new_unchecked (rc_ptr) } , _marker : PhantomData , _marker2 : PhantomData , alloc : Global , } }
```

## T017

```rust
unsafe fn from_raw (ptr : * const T) -> Self { unsafe { Weak :: from_raw_in (ptr , Global) } }
```

## T018

```rust
unsafe fn from_raw_in (ptr : * const T , alloc : A) -> Self { let ptr = if is_dangling (ptr) { ptr as * mut ArcInner < T > } else { let offset = unsafe { data_offset (ptr) } ; unsafe { ptr . byte_sub (offset) as * mut ArcInner < T > } } ; Weak { ptr : unsafe { NonNull :: new_unchecked (ptr) } , alloc } }
```

## T019

```rust
const unsafe fn assume (b : bool) { if ! b { unsafe { unreachable () } } }
```

## T020

```rust
const unsafe fn const_allocate (_size : usize , _align : usize) -> * mut u8 { crate :: ptr :: null_mut () }
```

## T021

```rust
const unsafe fn const_deallocate (_ptr : * mut u8 , _size : usize , _align : usize) { }
```

## T022

```rust
const unsafe fn typed_swap_nonoverlapping < T > (x : * mut T , y : * mut T) { unsafe { ptr :: swap_nonoverlapping (x , y , 1) } ; }
```

## T023

```rust
unsafe fn set_init (& mut self) -> & mut Self { self . init = true ; self }
```

## T024

```rust
unsafe fn as_mut (& mut self) -> & mut [MaybeUninit < T >] { unsafe { self . buf . buf . get_unchecked_mut (self . buf . filled ..) } }
```

## T025

```rust
unsafe fn set_init (& mut self) { self . buf . init = true ; }
```

## T026

```rust
unsafe fn align_to < U > (& self) -> (& [T] , & [U] , & [T]) { if U :: IS_ZST || T :: IS_ZST { return (self , & [] , & []) ; } let ptr = self . as_ptr () ; let offset = unsafe { crate :: ptr :: align_offset (ptr , align_of :: < U > ()) } ; if offset > self . len () { (self , & [] , & []) } else { let (left , rest) = self . split_at (offset) ; let (us_len , ts_len) = rest . align_to_offsets :: < U > () ; # [cfg (miri)] crate :: intrinsics :: miri_promise_symbolic_alignment (rest . as_ptr () . cast () , align_of :: < U > () ,) ; unsafe { (left , from_raw_parts (rest . as_ptr () as * const U , us_len) , from_raw_parts (rest . as_ptr () . add (rest . len () - ts_len) , ts_len) ,) } } }
```

## T027

```rust
unsafe fn align_to_mut < U > (& mut self) -> (& mut [T] , & mut [U] , & mut [T]) { if U :: IS_ZST || T :: IS_ZST { return (self , & mut [] , & mut []) ; } let ptr = self . as_ptr () ; let offset = unsafe { crate :: ptr :: align_offset (ptr , align_of :: < U > ()) } ; if offset > self . len () { (self , & mut [] , & mut []) } else { let (left , rest) = self . split_at_mut (offset) ; let (us_len , ts_len) = rest . align_to_offsets :: < U > () ; let rest_len = rest . len () ; let mut_ptr = rest . as_mut_ptr () ; # [cfg (miri)] crate :: intrinsics :: miri_promise_symbolic_alignment (mut_ptr . cast () as * const () , align_of :: < U > () ,) ; unsafe { (left , from_raw_parts_mut (mut_ptr as * mut U , us_len) , from_raw_parts_mut (mut_ptr . add (rest_len - ts_len) , ts_len) ,) } } }
```

## T028

```rust
const unsafe fn as_chunks_unchecked < # [rustc_panics_when_zero] const N : usize > (& self ,) -> & [[T ; N]] { assert_unsafe_precondition ! (check_language_ub , "" , (n : usize = N , len : usize = self . len ()) => n != 0 && len . is_multiple_of (n) ,) ; let new_len = unsafe { exact_div (self . len () , N) } ; unsafe { from_raw_parts (self . as_ptr () . cast () , new_len) } }
```

## T029

```rust
const unsafe fn as_chunks_unchecked_mut < # [rustc_panics_when_zero] const N : usize > (& mut self ,) -> & mut [[T ; N]] { assert_unsafe_precondition ! (check_language_ub , "" , (n : usize = N , len : usize = self . len ()) => n != 0 && len . is_multiple_of (n)) ; let new_len = unsafe { exact_div (self . len () , N) } ; unsafe { from_raw_parts_mut (self . as_mut_ptr () . cast () , new_len) } }
```

## T030

```rust
const unsafe fn get_unchecked < I > (& self , index : I) -> & I :: Output where I : [const] SliceIndex < Self >, { unsafe { & * index . get_unchecked (self) } }
```

## T031

```rust
const unsafe fn get_unchecked_mut < I > (& mut self , index : I) -> & mut I :: Output where I : [const] SliceIndex < Self >, { unsafe { & mut * index . get_unchecked_mut (self) } }
```

## T032

```rust
const unsafe fn split_at_mut_unchecked (& mut self , mid : usize) -> (& mut [T] , & mut [T]) { let len = self . len () ; let ptr = self . as_mut_ptr () ; assert_unsafe_precondition ! (check_library_ub , "" , (mid : usize = mid , len : usize = len) => mid <= len ,) ; unsafe { (from_raw_parts_mut (ptr , mid) , from_raw_parts_mut (ptr . add (mid) , unchecked_sub (len , mid)) ,) } }
```

## T033

```rust
const unsafe fn split_at_unchecked (& self , mid : usize) -> (& [T] , & [T]) { let len = self . len () ; let ptr = self . as_ptr () ; assert_unsafe_precondition ! (check_library_ub , "" , (mid : usize = mid , len : usize = len) => mid <= len ,) ; unsafe { (from_raw_parts (ptr , mid) , from_raw_parts (ptr . add (mid) , unchecked_sub (len , mid))) } }
```

## T034

```rust
const unsafe fn swap_unchecked (& mut self , a : usize , b : usize) { assert_unsafe_precondition ! (check_library_ub , "" , (len : usize = self . len () , a : usize = a , b : usize = b ,) => a < len && b < len ,) ; let ptr = self . as_mut_ptr () ; unsafe { ptr :: swap (ptr . add (a) , ptr . add (b)) ; } }
```

## T035

```rust
const unsafe fn as_ascii_unchecked (& self) -> & [ascii :: Char] { let byte_ptr : * const [u8] = self ; let ascii_ptr = byte_ptr as * const [ascii :: Char] ; unsafe { & * ascii_ptr } }
```

## T036

```rust
unsafe fn get_unchecked (self , slice : * const [T]) -> * const Self :: Output { unsafe { into_range_unchecked (slice . len () , self) . get_unchecked (slice) } }
```

## T037

```rust
unsafe fn get_unchecked_mut (self , slice : * mut [T]) -> * mut Self :: Output { unsafe { into_range_unchecked (slice . len () , self) . get_unchecked_mut (slice) } }
```

## T038

```rust
const unsafe fn from_mut_ptr_range < 'a , T > (range : Range < * mut T >) -> & 'a mut [T] { unsafe { from_raw_parts_mut (range . start , range . end . offset_from_unsigned (range . start)) } }
```

## T039

```rust
const unsafe fn from_ptr_range < 'a , T > (range : Range < * const T >) -> & 'a [T] { unsafe { from_raw_parts (range . start , range . end . offset_from_unsigned (range . start)) } }
```

## T040

```rust
const unsafe fn from_raw_parts < 'a , T > (data : * const T , len : usize) -> & 'a [T] { unsafe { ub_checks :: assert_unsafe_precondition ! (check_language_ub , "" , (data : * mut () = data as * mut () , size : usize = size_of ::< T > () , align : usize = align_of ::< T > () , len : usize = len ,) => ub_checks :: maybe_is_aligned_and_not_null (data , align , false) && ub_checks :: is_valid_allocation_size (size , len)) ; & * ptr :: slice_from_raw_parts (data , len) } }
```

## T041

```rust
const unsafe fn from_raw_parts_mut < 'a , T > (data : * mut T , len : usize) -> & 'a mut [T] { unsafe { ub_checks :: assert_unsafe_precondition ! (check_language_ub , "" , (data : * mut () = data as * mut () , size : usize = size_of ::< T > () , align : usize = align_of ::< T > () , len : usize = len ,) => ub_checks :: maybe_is_aligned_and_not_null (data , align , false) && ub_checks :: is_valid_allocation_size (size , len)) ; & mut * ptr :: slice_from_raw_parts_mut (data , len) } }
```

## T042

```rust
unsafe fn deallocate (& self , ptr : NonNull < u8 > , layout : Layout) { if layout . size () != 0 { unsafe { imp :: dealloc (ptr . as_ptr () , layout) } } }
```

## T043

```rust
unsafe fn grow (& self , ptr : NonNull < u8 > , old_layout : Layout , new_layout : Layout ,) -> Result < NonNull < [u8] > , AllocError > { unsafe { self . grow_impl (ptr , old_layout , new_layout , false) } }
```

## T044

```rust
unsafe fn grow_zeroed (& self , ptr : NonNull < u8 > , old_layout : Layout , new_layout : Layout ,) -> Result < NonNull < [u8] > , AllocError > { unsafe { self . grow_impl (ptr , old_layout , new_layout , true) } }
```

## T045

```rust
unsafe fn shrink (& self , ptr : NonNull < u8 > , old_layout : Layout , new_layout : Layout ,) -> Result < NonNull < [u8] > , AllocError > { debug_assert ! (new_layout . size () <= old_layout . size () , "") ; match new_layout . size () { 0 => unsafe { Allocator :: deallocate (self , ptr , old_layout) ; Ok (new_layout . dangling_ptr () . cast_slice (0)) } , new_size if old_layout . align () == new_layout . align () => unsafe { hint :: assert_unchecked (new_size <= old_layout . size ()) ; let raw_ptr = imp :: realloc (ptr . as_ptr () , old_layout , new_size) ; let ptr = NonNull :: new (raw_ptr) . ok_or (AllocError) ? ; Ok (ptr . cast_slice (new_size)) } , new_size => unsafe { let new_ptr = Allocator :: allocate (self , new_layout) ? ; ptr :: copy_nonoverlapping (ptr . as_ptr () , new_ptr . as_mut_ptr () , new_size) ; Allocator :: deallocate (self , ptr , old_layout) ; Ok (new_ptr) } , } }
```

