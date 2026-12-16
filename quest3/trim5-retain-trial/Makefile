obj-m += q3_retain_trial.o
q3_retain_trial-y := trial.o joint.o stream.o review.o stage.o inputs.o
AFLAGS_inputs.o += -I$(src)
$(obj)/inputs.o: $(src)/image.bin $(src)/initrd.bin $(src)/template.bin
