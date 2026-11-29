package fr.juke.util;

import net.minecraft.resources.ResourceKey;

/**
 * 1.21.1 reads a resource key with {@code ResourceKey#location()}; 1.21.11 and 26.x use
 * {@code ResourceKey#identifier()}. This file is carried per row so the rest of the mod is
 * one shared copy per loader.
 */
public final class ResourceIds {
    private ResourceIds() {
    }

    public static String of(ResourceKey<?> key) {
        return key.identifier().toString();
    }
}
