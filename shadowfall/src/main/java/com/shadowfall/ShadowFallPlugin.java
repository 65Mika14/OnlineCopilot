package com.shadowfall;

import org.bukkit.ChatColor;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.plugin.java.JavaPlugin;

public final class ShadowFallPlugin extends JavaPlugin implements Listener {

    @Override
    public void onEnable() {
        getServer().getPluginManager().registerEvents(this, this);
    }

    @EventHandler
    public void onPlayerJoin(PlayerJoinEvent event) {
        if (event.getPlayer().hasPlayedBefore()) {
            return;
        }

        event.getPlayer().sendMessage("");
        event.getPlayer().sendMessage(
                ChatColor.DARK_PURPLE + "✦ " + ChatColor.LIGHT_PURPLE
                        + "Добро пожаловать в ShadowFall!"
        );
        event.getPlayer().sendMessage(
                ChatColor.GRAY + "Рады, что ты теперь с нами."
        );
        event.getPlayer().sendMessage(
                ChatColor.GRAY + "Осваивайся, исследуй мир и не бойся просить помощи."
        );
        event.getPlayer().sendMessage(
                ChatColor.GOLD + "Пусть твоё приключение будет незабываемым!"
        );
        event.getPlayer().sendMessage("");
    }
}
