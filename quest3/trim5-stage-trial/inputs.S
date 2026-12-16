/* SPDX-License-Identifier: GPL-2.0-only */
/* Private inputs supplied only inside the isolated build tree. */
.section .init.rodata.q3inputs,"a",%progbits
.macro input name, file
	.balign 16
	.global \name
	.type \name, %object
\name:
	.incbin "\file"
	.size \name, .-\name
.endm
input q3_image, image.bin
input q3_initrd, initrd.bin
input q3_template, template.bin
